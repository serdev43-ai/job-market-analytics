import json
import os
import subprocess
from collections.abc import Iterator
from pathlib import Path

import psycopg2
import pytest

from jobmarket.config import PROJECT, Settings, dbt_environment

DEMO = Path(os.environ.get("DEMO_DIR") or ("/demo" if Path("/demo").exists() else Path(__file__).resolve().parents[2] / "demo"))
# dbt parses the project once per database and not once per test.
DBT_OUTPUT: dict[str, Path] = {}


def run_dbt(config: Settings, *arguments: str, extractor: str = "mock:2") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["dbt", "build", "--project-dir", str(PROJECT / "dbt"), "--profiles-dir", str(PROJECT / "dbt"), "--target-path", str(DBT_OUTPUT[config.warehouse]), *arguments],
        env=os.environ | dbt_environment(config, extractor),
        capture_output=True,
        text=True,
    )  # fmt: skip


CLEAN = ("--indirect-selection", "cautious", "--select", "staging", "clean", "exchange_rates", "pay_periods")


@pytest.fixture(params=["duckdb", "postgres"])
def config(request, tmp_path, tmp_path_factory) -> Iterator[Settings]:
    """Every test of the database runs on both engines."""
    host = os.environ.get("TEST_POSTGRES_HOST")
    if request.param == "postgres" and not host:
        pytest.skip("TEST_POSTGRES_HOST is not set")
    settings = Settings(
        warehouse=request.param,
        data_mode="demo",
        data_dir=tmp_path / "data",
        demo_dir=tmp_path / "demo",
        published_dir=tmp_path / "published",
        postgres_host=host or "",
    )
    if request.param not in DBT_OUTPUT:
        DBT_OUTPUT[request.param] = tmp_path_factory.mktemp("dbt")
    settings.data_dir.mkdir()
    settings.demo_dir.mkdir()
    if request.param == "postgres":
        connection = psycopg2.connect(host=host, user="jobs", password="jobs", dbname="demo")
        connection.autocommit = True
        connection.cursor().execute(
            "drop schema if exists raw, raw_staging, staging, clean, ai, marts cascade; create schema if not exists public"
        )
        connection.close()
    yield settings


TEXT = (
    "<p>Pebble Pay builds payment tools.</p><ul><li>Hands-on experience with Python, PostgreSQL</li>"
    "<li>3+ years of experience</li></ul><p>This is a fully remote position. Paid vacation and a learning budget.</p>"
)


def himalayas(number: int, **changes) -> dict:
    return {
        "guid": f"h{number}", "title": f"Python Developer {number}", "companyName": "Pebble Pay", "description": TEXT,
        "categories": ["Backend"], "parentCategories": ["Developer"], "locationRestrictions": [], "seniority": ["Mid-level"],
        "minSalary": None, "maxSalary": None, "currency": "USD", "salaryPeriod": "annual", "pubDate": 1_780_000_000 + number,
    } | changes  # fmt: skip


def jobicy(number: int, **changes) -> dict:
    return {
        "id": number, "url": "https://jobs.example/1", "jobTitle": f"Java Developer {number}", "companyName": "Tundra Travel",
        "jobDescription": TEXT.replace("Python", "Java"), "jobIndustry": ["Software Engineering"], "jobGeo": "Anywhere",
        "jobLevel": "Senior", "salaryMin": None, "salaryMax": None, "salaryCurrency": "USD", "salaryPeriod": "yearly",
        "pubDate": "2026-12-01T10:00:00+00:00",
    } | changes  # fmt: skip


def arbeitnow(number: int, **changes) -> dict:
    return {
        "slug": f"a{number}", "url": "https://jobs.example/2", "title": f"PHP Developer {number}", "company_name": "Maple Foods",
        "description": TEXT.replace("Python", "PHP"), "remote": True, "tags": ["IT"], "location": "Berlin", "created_at": 1_780_000_000 + number,
    } | changes  # fmt: skip


def write_demo(
    config: Settings, h: list[dict] | None = None, j: list[dict] | None = None, a: list[dict] | None = None
) -> None:
    files = {"himalayas": h or [himalayas(1)], "jobicy": j or [jobicy(1)], "arbeitnow": a or [arbeitnow(1)]}
    for name, records in files.items():
        (config.demo_dir / f"{name}.json").write_text(json.dumps(records))
