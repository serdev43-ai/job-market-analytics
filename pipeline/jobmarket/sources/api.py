"""Pages of postings from the public APIs, newest first. Terms of use of every source are in the README."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Any

from dlt.sources.helpers import requests

Row = dict[str, Any]
Page = list[Row]
GetJson = Callable[[str, dict[str, Any]], dict[str, Any]]

HEADERS = {"User-Agent": "job-market-analytics", "Accept": "application/json"}


class UnexpectedResponse(Exception):
    """The API has changed. Loud failure is better than a dashboard that quietly stops updating."""


def get_json(url: str, parameters: dict[str, Any]) -> dict[str, Any]:
    # The dlt client repeats the request after a timeout, 429 and 5xx.
    response = requests.get(url, params=parameters, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response.json()


def _records(answer: dict[str, Any], key: str, required: set[str], first: bool) -> Page:
    records = answer.get(key)
    if not isinstance(records, list) or (first and not records):
        raise UnexpectedResponse(f"no '{key}' in the response")
    for record in records:
        if missing := required - record.keys():
            raise UnexpectedResponse(f"fields are missing: {', '.join(sorted(missing))}")
    return records


def jobicy_pages(get: GetJson, max_pages: int) -> Iterator[Page]:
    parameters: dict[str, Any] = {
        "count": 100,
        "industry": "engineering,data-science,admin,cybersecurity,qa-testing",
    }
    for number in range(max_pages):
        answer = get("https://jobicy.com/api/jobs", parameters)
        yield _records(answer, "jobs", {"id", "jobTitle", "jobDescription", "pubDate"}, number == 0)
        if not answer.get("hasMore") or not answer.get("nextCursor"):
            return
        parameters = parameters | {"cursor": answer["nextCursor"]}


def himalayas_pages(get: GetJson, max_pages: int) -> Iterator[Page]:
    parameters: dict[str, Any] = {"limit": 20}
    for number in range(max_pages):
        answer = get("https://himalayas.app/jobs/api", parameters)
        yield _records(answer, "jobs", {"guid", "title", "description", "pubDate"}, number == 0)
        if not answer.get("nextCursor"):
            return
        parameters = parameters | {"cursor": answer["nextCursor"]}


def arbeitnow_pages(get: GetJson, max_pages: int) -> Iterator[Page]:
    for number in range(1, max_pages + 1):
        answer = get("https://www.arbeitnow.com/api/job-board-api", {"page": number})
        yield _records(answer, "data", {"slug", "title", "description", "created_at"}, number == 1)
        if not (answer.get("links") or {}).get("next"):
            return


def _text(value: Any) -> str | None:
    """Lists become "a, b": both databases read plain text in the same way."""
    if isinstance(value, list):
        return ", ".join(map(str, value)) or None
    return None if value is None else str(value)


def _number(value: Any) -> float | None:
    try:
        return float(value) or None
    except TypeError, ValueError:
        return None


def _from_unix(value: Any) -> datetime:
    return datetime.fromtimestamp(int(value), UTC)


def jobicy_row(job: Row) -> Row:
    return {
        "id": str(job["id"]),
        "url": job.get("url"),
        "title": job["jobTitle"],
        "company": job.get("companyName"),
        "description": job["jobDescription"],
        "industry": _text(job.get("jobIndustry")),
        "location": _text(job.get("jobGeo")),
        "level": _text(job.get("jobLevel")),
        "salary_min": _number(job.get("salaryMin")),
        "salary_max": _number(job.get("salaryMax")),
        "salary_currency": job.get("salaryCurrency"),
        "salary_period": job.get("salaryPeriod"),
        "published_at": datetime.fromisoformat(job["pubDate"]).astimezone(UTC),
    }


def himalayas_row(job: Row) -> Row:
    return {
        "guid": job["guid"],
        "title": job["title"],
        "company": job.get("companyName"),
        "description": job["description"],
        "categories": _text([*(job.get("parentCategories") or []), *(job.get("categories") or [])]),
        "location": _text(job.get("locationRestrictions")),
        "seniority": _text(job.get("seniority")),
        "salary_min": _number(job.get("minSalary")),
        "salary_max": _number(job.get("maxSalary")),
        "salary_currency": job.get("currency"),
        "salary_period": job.get("salaryPeriod"),
        "published_at": _from_unix(job["pubDate"]),
    }


def arbeitnow_row(job: Row) -> Row:
    return {
        "slug": job["slug"],
        "url": job.get("url"),
        "title": job["title"],
        "company": job.get("company_name"),
        "description": job["description"],
        "tags": _text(job.get("tags")),
        "location": _text(job.get("location")),
        "remote": bool(job.get("remote")),
        "published_at": _from_unix(job["created_at"]),
    }
