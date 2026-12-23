"""The whole process as Dagster assets: load -> clean -> read with AI -> build marts -> check -> publish."""

import os
from collections.abc import Iterator, Mapping
from dataclasses import asdict
from typing import Any

import dagster as dg
from dagster_dbt import DagsterDbtTranslator, DagsterDbtTranslatorSettings, DbtCliResource, DbtProject, dbt_assets

from jobmarket import alerts
from jobmarket.config import PROJECT, dbt_environment, settings
from jobmarket.enrich import enrich
from jobmarket.extraction.service import make_extractor
from jobmarket.ingest import SOURCES, ingest
from jobmarket.publish import publish

config = settings()
extractor = make_extractor(config)
# dbt takes the database and the version of the extractor from the environment.
os.environ.update(dbt_environment(config, extractor.version))

project = DbtProject(project_dir=PROJECT / "dbt", profiles_dir=PROJECT / "dbt")
# One folder per step instead of one per run, so old logs do not pile up. Runs never overlap.
DBT_OUTPUT = config.data_dir / "dbt"
RETRY = dg.RetryPolicy(max_retries=2, delay=30, backoff=dg.Backoff.EXPONENTIAL, jitter=dg.Jitter.PLUS_MINUS)


class Translator(DagsterDbtTranslator):
    def __init__(self) -> None:
        super().__init__(DagsterDbtTranslatorSettings(enable_asset_checks=True, enable_source_tests_as_checks=True))

    def get_group_name(self, dbt_resource_props: Mapping[str, Any]) -> str | None:
        schema = dbt_resource_props["schema"]
        return "clean" if schema in ("staging", "clean") else schema


def raw_asset(name: str) -> dg.AssetsDefinition:
    @dg.asset(
        key=["raw", SOURCES[name].table],
        group_name="raw",
        kinds={"dlt", config.warehouse},
        retry_policy=RETRY,
        description=f"New postings from {name}. Only what was published since the previous run.",
    )
    def load(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
        rows = ingest(name, config)
        context.log.info("%s: %d new postings", name, rows)
        return dg.MaterializeResult(metadata={"new_postings": rows})

    return load


@dbt_assets(
    manifest=project.manifest_path,
    project=project,
    select="staging clean exchange_rates pay_periods",
    name="clean_postings",
    dagster_dbt_translator=Translator(),
)
def clean_postings(context: dg.AssetExecutionContext, dbt: DbtCliResource) -> Iterator[Any]:
    # "cautious" leaves the tests that also need the marts for the second dbt step.
    arguments = ["build", "--indirect-selection", "cautious"]
    yield from dbt.cli(arguments, context=context, target_path=DBT_OUTPUT / "clean").stream()


@dg.multi_asset(
    specs=[
        dg.AssetSpec(["ai", "extractions"], deps=[["clean", "postings"]], group_name="ai", kinds={"anthropic"}),
        dg.AssetSpec(["ai", "extraction_skills"], deps=[["clean", "postings"]], group_name="ai", kinds={"anthropic"}),
    ],
    retry_policy=RETRY,
)
def ai_extraction(context: dg.AssetExecutionContext) -> Iterator[dg.MaterializeResult]:
    """Only texts that this model with this prompt has not seen yet."""
    summary = enrich(config, extractor)
    context.log.info("%s: %s", extractor.version, summary)
    if summary.waiting:
        context.log.warning("%d postings wait for the next run because of AI_MAX_POSTINGS", summary.waiting)
    yield dg.MaterializeResult(asset_key=["ai", "extractions"], metadata=asdict(summary))
    yield dg.MaterializeResult(asset_key=["ai", "extraction_skills"])


@dbt_assets(
    manifest=project.manifest_path,
    project=project,
    select="marts",
    name="marts",
    dagster_dbt_translator=Translator(),
)
def marts(context: dg.AssetExecutionContext, dbt: DbtCliResource) -> Iterator[Any]:
    yield from dbt.cli(["build"], context=context, target_path=DBT_OUTPUT / "marts").stream()


MARTS = [
    "direction_demand", "direction_weeks", "skill_demand", "salary_levels", "english_levels", "jobs", "data_quality_issues",
]  # fmt: skip


@dg.asset(deps=[["marts", name] for name in MARTS], group_name="dashboard", kinds={"json"})
def dashboard() -> dg.MaterializeResult:
    """The file behind the dashboard. Failed checks stop the run before this step."""
    path = publish(config, extractor.version)
    return dg.MaterializeResult(metadata={"path": str(path), "bytes": path.stat().st_size})


# One process for all steps: DuckDB allows a single writer.
refresh = dg.define_asset_job("refresh", selection=dg.AssetSelection.all(), executor_def=dg.in_process_executor)
every_morning = dg.ScheduleDefinition(
    job=refresh,
    cron_schedule=os.environ.get("REFRESH_CRON") or "0 6 * * *",
    execution_timezone=os.environ.get("TIMEZONE") or "Europe/Kyiv",
    default_status=dg.DefaultScheduleStatus.RUNNING,
)


@dg.run_failure_sensor(default_status=dg.DefaultSensorStatus.RUNNING, minimum_interval_seconds=30)
def failure_alert(context: dg.RunFailureSensorContext) -> None:
    steps = [
        (event.step_key or "run", _reason(event.event_specific_data)) for event in context.get_step_failure_events()
    ]
    steps = steps or [("run", context.failure_event.message or "")]
    run = context.dagster_run
    alerts.send(config, alerts.failure_text(run.job_name, run.run_id, steps, config.dagster_url))


def _reason(data: Any) -> str:
    error = getattr(data, "error", None)
    while error is not None and error.cause is not None:
        error = error.cause
    return alerts.reason(error.message) if error else ""


defs = dg.Definitions(
    assets=[*(raw_asset(name) for name in SOURCES), clean_postings, ai_extraction, marts, dashboard],
    jobs=[refresh],
    schedules=[every_morning],
    sensors=[failure_alert],
    resources={"dbt": DbtCliResource(project_dir=project)},
)
