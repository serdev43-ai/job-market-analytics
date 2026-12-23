import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from jobmarket.extraction.claude import ClaudeExtractor, TemporaryFailure
from jobmarket.extraction.evidence import numbers_in, verify
from jobmarket.extraction.mock import MockExtractor
from jobmarket.extraction.schema import JobFacts
from jobmarket.extraction.service import extract
from jobmarket.extraction.taxonomy import canonical, find_skills

EMPTY = dict.fromkeys(JobFacts.model_fields) | {"direction": "backend", "skills": []}


def facts(**changes) -> JobFacts:
    return JobFacts.model_validate(EMPTY | changes)


@pytest.mark.parametrize(
    ("text", "skills"),
    [
        ("JavaScript and TypeScript", ["JavaScript", "TypeScript"]),
        ("We go to market with Python, Go, and SQL", ["Python", "Go", "SQL"]),
        ("R&D team, C++ and C#", ["C++", "C#"]),
        ("the rest of the team, spring 2026", []),
        ("React Native app", ["React Native"]),
        ("postgres, k8s, NodeJS", ["Node.js", "PostgreSQL", "Kubernetes"]),
    ],
)
def test_find_skills(text, skills):
    assert find_skills(text) == skills


def test_spellings_become_one_name():
    assert [canonical(name) for name in ("golang", "K8S", "Vue.js", "SomethingNew")] == [
        "Go",
        "Kubernetes",
        "Vue",
        "SomethingNew",
    ]


def test_numbers_are_read_in_different_formats():
    text = "80k, 60-75k, €85.000, 14 000 PLN, $120,000, 17.50 per hour"
    assert {80_000, 60_000, 75_000, 85_000, 14_000, 120_000, 17.5} <= numbers_in(text)


def test_facts_without_evidence_are_removed():
    text = "Python developer. We pay $100k - $120k. English B2."
    good = facts(
        skills=["python"],
        salary_min=100_000,
        salary_max=120_000,
        salary_currency="USD",
        english_level="upper_intermediate",
        english_quote="English  b2",
    )
    checked, removed = verify(good, text)
    assert removed == []
    assert (
        checked.skills == ["Python"] and checked.salary_max == 120_000 and checked.english_level == "upper_intermediate"
    )

    invented = facts(
        skills=["Python", "Rust"],
        salary_min=90_000,
        salary_currency="USD",
        english_level="fluent",
        english_quote="fluent English",
    )
    checked, removed = verify(invented, text)
    assert removed == ["skill: Rust", "salary", "english"]
    assert (checked.skills, checked.salary_min, checked.salary_currency, checked.english_level) == (
        ["Python"],
        None,
        None,
        None,
    )


def answer(body, stop_reason="end_turn"):
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=body)],
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )


class FakeClient:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        result = self.answers.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def test_claude_is_told_why_the_answer_was_rejected():
    client = FakeClient(answer(json.dumps(EMPTY | {"direction": "astronaut"})), answer(json.dumps(EMPTY)))
    result = extract(ClaudeExtractor("key", "claude-opus-5-6", client), "Backend Developer\n\ntext")
    assert result.facts.direction == "backend"
    assert (result.input_tokens, result.output_tokens) == (200, 40)
    assert "direction" in client.requests[1]["messages"][0]["content"].partition("rejected:")[2]


def test_unfinished_answer_is_not_used():
    client = FakeClient(answer("{}", "max_tokens"), answer("not json"))
    result = extract(ClaudeExtractor("key", "claude-opus-5-6", client), "text")
    assert result.facts is None and "JSON" in result.error


def test_outage_is_not_a_bad_answer():
    error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com"))
    with pytest.raises(TemporaryFailure):
        extract(ClaudeExtractor("key", "claude-opus-5-6", FakeClient(error)), "text")


def test_mock_reads_a_simple_posting():
    text = "Senior Data Engineer\n\nPython, dbt\nFluent English\n€80k–€95k a year\nWe work in a hybrid setup."
    result = extract(MockExtractor(), text).facts
    assert (result.direction, result.seniority, result.work_format, result.english_level) == (
        "data",
        "senior",
        "hybrid",
        "fluent",
    )
    assert (result.salary_min, result.salary_max, result.salary_currency, result.salary_period) == (
        80_000,
        95_000,
        "EUR",
        "year",
    )


@pytest.mark.parametrize(
    ("line", "salary"),
    [
        ("The range is currently $210,800.00 - $272,800.00.", (210_800, 272_800, "year")),
        ("Tier 1: $184,00 – $218,500 Tier 2: $175,000 – $208,000", (175_000, 208_000, "year")),
        ("€5.500 - €7.000 per month", (5500, 7000, "month")),
        ("€5.500 - €7.000", (None, None, None)),
    ],
)
def test_mock_reads_salaries_from_real_postings(line, salary):
    found = extract(MockExtractor(), f"Backend Developer\n\n{line}").facts
    assert (found.salary_min, found.salary_max, found.salary_period) == salary
