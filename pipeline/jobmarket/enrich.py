"""Sends new postings to the model and keeps every answer, so that nothing is paid for twice."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import batched
from typing import Any

from jobmarket.config import Settings
from jobmarket.extraction.claude import TemporaryFailure
from jobmarket.extraction.service import Extraction, Extractor, extract, posting_text
from jobmarket.warehouse import Warehouse, connect

PARALLEL_CALLS = 4
BATCH = 40
# A posting that the model cannot handle is not sent again and again.
MAX_FAILURES = 3

TABLES = """
create schema if not exists ai;
create table if not exists ai.extractions (
    content_hash varchar not null,
    extractor varchar not null,
    status varchar not null,
    direction varchar,
    seniority varchar,
    salary_min double precision,
    salary_max double precision,
    salary_currency varchar,
    salary_period varchar,
    work_format varchar,
    english_level varchar,
    english_quote varchar,
    removed_facts varchar,
    error varchar,
    failures integer not null,
    input_tokens integer not null,
    output_tokens integer not null,
    extracted_at timestamp not null,
    primary key (content_hash, extractor)
);
create table if not exists ai.extraction_skills (
    content_hash varchar not null,
    extractor varchar not null,
    skill varchar not null,
    primary key (content_hash, extractor, skill)
);
"""

# The key is the text itself. The same posting on two sites, or the same text under a new ID, is one call.
PENDING = """
select p.content_hash, min(p.title) as title, min(p.body) as body, max(coalesce(e.failures, 0)) as failures
from clean.postings p
left join ai.extractions e on e.content_hash = p.content_hash and e.extractor = %s
where e.content_hash is null or (e.status = 'failed' and e.failures < %s)
group by p.content_hash
order by max(p.published_at) desc
"""


@dataclass
class Summary:
    processed: int = 0
    failed: int = 0
    waiting: int = 0
    removed_facts: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


def create_tables(warehouse: Warehouse) -> None:
    for statement in TABLES.split(";"):
        if statement.strip():
            warehouse.run(statement)


def _save(warehouse: Warehouse, version: str, posting: dict[str, Any], result: Extraction) -> None:
    key = (posting["content_hash"], version)
    facts = result.facts.model_dump() if result.facts else {}
    skills = facts.pop("skills", [])
    row = {
        "content_hash": key[0],
        "extractor": version,
        "status": "ok" if result.facts else "failed",
        **facts,
        "removed_facts": "; ".join(result.removed) or None,
        "error": result.error,
        "failures": 0 if result.facts else posting["failures"] + 1,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "extracted_at": datetime.now(UTC).replace(tzinfo=None),
    }
    with warehouse.transaction():
        warehouse.run("delete from ai.extractions where content_hash = %s and extractor = %s", key)
        warehouse.run(
            f"insert into ai.extractions ({', '.join(row)}) values ({', '.join(['%s'] * len(row))})",
            list(row.values()),
        )
        for skill in skills:
            warehouse.run("insert into ai.extraction_skills values (%s, %s, %s)", (*key, skill))


def enrich(config: Settings, extractor: Extractor) -> Summary:
    summary = Summary()
    with connect(config) as warehouse:
        create_tables(warehouse)
        pending = warehouse.rows(PENDING, (extractor.version, MAX_FAILURES))
        # The limit protects the budget. The mock is free, so it takes everything.
        limit = config.ai_max_postings if config.llm_driver == "claude" else len(pending)
        summary.waiting = max(0, len(pending) - limit)

        def ask(posting: dict[str, Any]) -> Extraction | TemporaryFailure:
            try:
                return extract(extractor, posting_text(posting["title"], posting["body"]))
            except TemporaryFailure as error:
                return error

        with ThreadPoolExecutor(PARALLEL_CALLS) as pool:
            for batch in batched(pending[:limit], BATCH, strict=False):
                failure: TemporaryFailure | None = None
                for posting, result in zip(batch, pool.map(ask, batch), strict=True):
                    if isinstance(result, TemporaryFailure):
                        failure = result
                        continue
                    _save(warehouse, extractor.version, posting, result)
                    summary.processed += 1
                    summary.failed += result.facts is None
                    summary.removed_facts += len(result.removed)
                    summary.input_tokens += result.input_tokens
                    summary.output_tokens += result.output_tokens
                if failure:
                    # Everything paid for is already saved. Dagster repeats the step, and it continues from here.
                    raise failure
    return summary
