"""Writes the file that the dashboard reads. It runs after all checks, so a bad load never reaches the page."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from jobmarket.config import Settings
from jobmarket.warehouse import connect

LEVELS = ["intern", "junior", "middle", "senior", "lead"]
SKILLS_SHOWN = 40
# A share based on a handful of jobs jumps without any reason.
MIN_JOBS_FOR_CHANGE = 10
# Two full periods of 28 days.
DAYS_FOR_COMPARISON = 56

QUERIES = {
    "directions": "select * from marts.direction_demand order by jobs desc, direction",
    "weeks": "select week, direction, jobs, share from marts.direction_weeks order by week, direction",
    "skills": f"select * from marts.skill_demand order by jobs desc, skill limit {SKILLS_SHOWN}",
    "salaries": "select seniority, jobs, low_usd, median_usd, high_usd from marts.salary_levels",
    "english": "select english_level, jobs from marts.english_levels order by jobs desc",
    "formats": "select work_format, count(*) as jobs from marts.jobs where work_format is not null group by work_format order by 2 desc",
    "sources": "select source, count(*) as jobs from marts.jobs group by source order by source",
    "issues": "select issue, consequence, count(*) as postings from marts.data_quality_issues group by issue, consequence order by 3 desc, 1",
}
TOTALS = """
select
    (select count(*) from clean.all_postings) as loaded,
    count(*) as jobs,
    count(salary_usd) as with_salary,
    min(published_on) as first_day,
    max(published_on) as last_day
from marts.jobs
"""


def _plain(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, date):
        return value.isoformat()
    return value


def build(config: Settings, extractor: str) -> dict[str, Any]:
    with connect(config) as warehouse:
        data: dict[str, Any] = {
            name: [{key: _plain(value) for key, value in row.items()} for row in warehouse.rows(sql)]
            for name, sql in QUERIES.items()
        }
        totals = warehouse.rows(TOTALS)[0]
    if not totals["jobs"]:
        raise ValueError("There are no jobs to publish")

    enough_history = (totals["last_day"] - totals["first_day"]).days + 1 >= DAYS_FOR_COMPARISON
    for row in [*data["directions"], *data["skills"]]:
        comparable = enough_history and row["jobs_last"] + row["jobs_previous"] >= MIN_JOBS_FOR_CHANGE
        row["change"] = round(row["share_last"] - row["share_previous"], 4) if comparable else None
        for name in ("share_last", "share_previous", "jobs_last", "jobs_previous"):
            del row[name]
    data["salaries"].sort(key=lambda row: LEVELS.index(row["seniority"]))
    return {
        "mode": config.data_mode,
        "extractor": extractor,
        "updated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "totals": {key: _plain(value) for key, value in totals.items()},
        "enough_history": enough_history,
        **data,
    }


def publish(config: Settings, extractor: str) -> Path:
    data = build(config, extractor)
    config.published_dir.mkdir(parents=True, exist_ok=True)
    target = config.published_dir / "dashboard.json"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False))
    # A visitor sees the old file or the new one, never a half of it.
    temporary.replace(target)
    return target
