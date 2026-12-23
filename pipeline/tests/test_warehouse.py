"""The path from the APIs to the dashboard on DuckDB and PostgreSQL."""

import json

import pytest
from conftest import CLEAN, DEMO, arbeitnow, himalayas, jobicy, run_dbt, write_demo

from jobmarket.enrich import enrich
from jobmarket.extraction.claude import TemporaryFailure
from jobmarket.extraction.mock import MockExtractor
from jobmarket.ingest import SOURCES, ingest
from jobmarket.publish import publish
from jobmarket.warehouse import connect


class CountingExtractor(MockExtractor):
    def __init__(self) -> None:
        self.texts: list[str] = []

    def extract(self, text, feedback=None):
        self.texts.append(text)
        return super().extract(text, feedback)


def load(config) -> None:
    for name in SOURCES:
        ingest(name, config)
    result = run_dbt(config, *CLEAN)
    assert result.returncode == 0, result.stdout


def build(config) -> dict:
    load(config)
    enrich(config, MockExtractor())
    result = run_dbt(config, "--select", "marts")
    assert result.returncode == 0, result.stdout
    return json.loads(publish(config, "mock:2").read_text())


def rows(config, sql):
    with connect(config) as warehouse:
        return warehouse.rows(sql)


def test_demo_data_reaches_the_dashboard(config):
    config = config.model_copy(update={"demo_dir": DEMO})
    data = build(config)
    issues = {row["issue"]: row["postings"] for row in data["issues"]}
    # The generator hides 28 copies, 4 + 4 empty fields and 7 wrong salaries.
    assert issues["duplicate"] >= 28
    assert (issues["missing_company"], issues["missing_description"]) == (4, 4)
    assert issues["salary_too_low"] + issues["salary_too_high"] + issues["salary_min_above_max"] == 7
    assert data["totals"]["loaded"] == data["totals"]["jobs"] + sum(
        row["postings"] for row in data["issues"] if row["consequence"] != "salary is ignored"
    )
    change = {row["direction"]: row["change"] for row in data["directions"]}
    assert change["ai_ml"] > 0 > change["frontend"]
    medians = [row["median_usd"] for row in data["salaries"]]
    assert medians == sorted(medians)
    assert data["enough_history"] is True


def test_second_run_loads_only_new_postings(config):
    write_demo(config, h=[himalayas(2), himalayas(1)])
    assert ingest("himalayas", config) == 2
    assert ingest("himalayas", config) == 0
    write_demo(config, h=[himalayas(3), himalayas(2), himalayas(1)])
    assert ingest("himalayas", config) == 1
    # An updated posting replaces the old one.
    write_demo(config, h=[himalayas(1, title="Go Engineer", pubDate=1_780_000_009), himalayas(3)])
    ingest("himalayas", config)
    titles = {row["guid"]: row["title"] for row in rows(config, "select guid, title from raw.himalayas_jobs")}
    assert titles == {"h1": "Go Engineer", "h2": "Python Developer 2", "h3": "Python Developer 3"}


def test_duplicates_and_broken_postings_are_marked(config):
    day = 86_400
    first = himalayas(1, title="Backend-Entwickler (m/w/d)", companyName="Pebble Pay GmbH", pubDate=1_780_000_000)
    write_demo(
        config,
        h=[
            first,
            himalayas(2, title="Backend Entwickler", companyName="Pebble Pay", pubDate=1_780_000_000 + 40 * day),
            himalayas(3, companyName=""),
            himalayas(4, description="<p> </p>"),
            himalayas(5, title="Nurse", categories=["Care"], parentCategories=["Health"]),
            himalayas(6, title="C# Developer"),
            himalayas(7, title="C++ Developer"),
            *(himalayas(number) for number in range(20, 32)),
        ],
        a=[
            arbeitnow(
                1, title="Backend Entwickler (Remote)", company_name="PEBBLE PAY", created_at=1_780_000_000 + 2 * day
            )
        ],
    )
    load(config)
    problems = {
        row["posting_id"]: row["problem"] for row in rows(config, "select posting_id, problem from clean.all_postings")
    }
    assert problems["himalayas:h1"] is None
    assert problems["arbeitnow:a1"] == "duplicate"
    # More than 30 days after the previous copy: the company is hiring again.
    assert problems["himalayas:h2"] is None
    assert problems["himalayas:h3"] == "missing_company"
    assert problems["himalayas:h4"] == "missing_description"
    assert problems["himalayas:h5"] == "not_it"
    assert problems["himalayas:h6"] is None and problems["himalayas:h7"] is None


def test_html_becomes_readable_text(config):
    write_demo(
        config,
        h=[
            himalayas(
                1,
                description="<h3>Team &amp; stack</h3><ul><li>Vue&nbsp;3</li><li>R&amp;D</li></ul>"
                + "<p>text</p>" * 30,
            )
        ],
    )
    load(config)
    body = rows(config, "select body from clean.postings where source = 'himalayas'")[0]["body"]
    assert body.splitlines()[:3] == ["Team & stack", "Vue 3", "R&D"]


def test_salary_is_converted_and_checked(config):
    write_demo(
        config,
        h=[
            himalayas(1, minSalary=100_000, maxSalary=140_000),
            himalayas(2, minSalary=50, maxSalary=70, salaryPeriod="hourly", currency="EUR"),
            himalayas(3, minSalary=4000, maxSalary=4500),
            himalayas(4, minSalary=140_000, maxSalary=100_000),
            himalayas(5, minSalary=100_000, maxSalary=140_000, currency="XYZ"),
        ],
    )
    build(config)
    found = {
        row["posting_id"][-2:]: row
        for row in rows(
            config, "select posting_id, salary_usd, salary_problem from marts.jobs where source = 'himalayas'"
        )
    }
    assert (found["h1"]["salary_usd"], found["h1"]["salary_problem"]) == (120_000, None)
    # 60 EUR × 1800 hours × 1.07
    assert found["h2"]["salary_usd"] == 115_560
    assert (found["h3"]["salary_usd"], found["h3"]["salary_problem"]) == (None, "salary_too_low")
    assert found["h4"]["salary_problem"] == "salary_min_above_max"
    assert found["h5"]["salary_problem"] == "salary_unknown_currency"


def test_the_same_text_is_never_sent_twice(config):
    same = "Python Developer"
    write_demo(config, h=[himalayas(1, title=same), himalayas(2, title=same, companyName="Maple Foods")])
    load(config)
    extractor = CountingExtractor()
    assert enrich(config, extractor).processed == 3
    assert len(extractor.texts) == 3  # four postings, two of them with the same text
    assert enrich(config, extractor).processed == 0

    # A new prompt or model starts from zero.
    extractor.version = "mock:next"
    assert enrich(config, extractor).processed == 3


def test_paid_answers_survive_an_outage(config):
    write_demo(config)
    load(config)

    class Unstable(CountingExtractor):
        def extract(self, text, feedback=None):
            if text.startswith("Java"):
                raise TemporaryFailure("no connection")
            return super().extract(text, feedback)

    with pytest.raises(TemporaryFailure):
        enrich(config, Unstable())
    assert enrich(config, MockExtractor()).processed == 1


def test_budget_limit_and_unusable_answers(config):
    write_demo(config)
    load(config)

    class Broken(CountingExtractor):
        def extract(self, text, feedback=None):
            self.texts.append(text)
            return {"direction": "astronaut"}, 10, 5

    paid = config.model_copy(update={"llm_driver": "claude", "ai_max_postings": 2})
    summary = enrich(paid, Broken())
    assert (summary.processed, summary.failed, summary.waiting) == (2, 2, 1)
    # Two attempts per posting, both are paid.
    assert summary.input_tokens == 40

    broken = Broken()
    for _ in range(5):
        enrich(config, broken)
    # Nobody pays forever for a posting that cannot be read: three runs, two attempts each.
    assert len(broken.texts) == (2 * 2 + 3) * 2


def test_wave_of_empty_fields_stops_the_run(config):
    write_demo(config, j=[jobicy(number, companyName="") for number in range(5)])
    for name in SOURCES:
        ingest(name, config)
    result = run_dbt(config, *CLEAN)
    assert result.returncode != 0
    assert "most_postings_are_usable" in result.stdout
