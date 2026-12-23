"""Incremental loading of raw postings with dlt."""

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import dlt
from dlt.common.pipeline import LoadInfo

from jobmarket.config import Settings
from jobmarket.sources import api


@dataclass(frozen=True)
class Source:
    table: str
    key: str
    list_key: str
    pages: Callable[[api.GetJson, int], Iterator[api.Page]]
    row: Callable[[api.Row], api.Row]
    numbers: tuple[str, ...] = ()
    texts: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()


SALARY = ("salary_min", "salary_max")
SOURCES = {
    "jobicy": Source(
        "jobicy_jobs", "id", "jobs", api.jobicy_pages, api.jobicy_row, SALARY,
        ("url", "industry", "location", "level", "salary_currency", "salary_period"),
    ),
    "himalayas": Source(
        "himalayas_jobs", "guid", "jobs", api.himalayas_pages, api.himalayas_row, SALARY,
        ("categories", "location", "seniority", "salary_currency", "salary_period"),
    ),
    "arbeitnow": Source(
        "arbeitnow_jobs", "slug", "data", api.arbeitnow_pages, api.arbeitnow_row, (),
        ("url", "tags", "location"), ("remote",),
    ),
}  # fmt: skip


def _columns(source: Source) -> dict[str, Any]:
    """Declared up front: a column exists even when no posting has a value for it yet."""
    types = {source.key: "text", "title": "text", "company": "text", "description": "text", "published_at": "timestamp"}
    types |= dict.fromkeys(source.numbers, "double")
    types |= dict.fromkeys(source.texts, "text")
    types |= dict.fromkeys(source.flags, "bool")
    return {name: {"data_type": kind} for name, kind in types.items()}


def demo_api(name: str, config: Settings) -> api.GetJson:
    """Fictional postings in exactly the format of the real API, so the demo runs the same code."""
    source = SOURCES[name]
    records = json.loads((config.demo_dir / f"{name}.json").read_text())
    return lambda url, parameters: {source.list_key: records}


def make_resource(name: str, get: api.GetJson, since: datetime, max_pages: int) -> Any:
    source = SOURCES[name]

    @dlt.resource(
        name=source.table,
        primary_key=source.key,
        write_disposition="merge",
        columns=_columns(source),
        max_table_nesting=0,
    )
    def postings(
        # "desc" stops reading at the first page that the previous run has already seen.
        published=dlt.sources.incremental("published_at", initial_value=since, row_order="desc"),  # noqa: B008
    ) -> Iterator[Any]:
        yield dlt.mark.materialize_table_schema()
        for page in source.pages(get, max_pages):
            rows = [source.row(job) for job in page]
            yield sorted(rows, key=lambda row: row["published_at"], reverse=True)

    return postings


def make_pipeline(config: Settings) -> dlt.Pipeline:
    if config.warehouse == "duckdb":
        config.data_dir.mkdir(parents=True, exist_ok=True)
        destination = dlt.destinations.duckdb(str(config.duckdb_path))
    else:
        login = f"{config.postgres_user}:{config.postgres_password}@{config.postgres_host}:{config.postgres_port}"
        destination = dlt.destinations.postgres(f"postgresql://{login}/{config.data_mode}")
    return dlt.pipeline(
        pipeline_name=f"postings_{config.data_mode}_{config.warehouse}",
        destination=destination,
        dataset_name="raw",
        pipelines_dir=str(config.data_dir / "dlt"),
    )


def ingest(name: str, config: Settings, get: api.GetJson | None = None) -> int:
    """Loads new postings of one source and returns their number."""
    demo = config.data_mode == "demo"
    get = get or (demo_api(name, config) if demo else api.get_json)
    since = datetime(2020, 1, 1, tzinfo=UTC) if demo else datetime.now(UTC) - timedelta(days=config.first_load_days)
    pipeline = make_pipeline(config)
    info: LoadInfo = pipeline.run(make_resource(name, get, since, config.max_pages))
    info.raise_on_failed_jobs()
    return pipeline.last_trace.last_normalize_info.row_counts.get(SOURCES[name].table, 0)
