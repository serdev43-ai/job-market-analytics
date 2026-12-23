"""Public APIs, alerts and the definition of the process. Nothing here goes to the network."""

import dagster as dg
import pytest
import requests
from conftest import arbeitnow, himalayas, jobicy

from jobmarket import alerts
from jobmarket.config import Settings
from jobmarket.definitions import defs
from jobmarket.publish import compare
from jobmarket.sources import api


class FakeApi:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests = []

    def __call__(self, url, parameters):
        self.requests.append(parameters)
        return self.answers.pop(0)


def test_pages_follow_the_cursor():
    get = FakeApi({"jobs": [jobicy(2)], "hasMore": True, "nextCursor": "abc"}, {"jobs": [jobicy(1)], "hasMore": False})
    assert [page[0]["id"] for page in api.jobicy_pages(get, 10)] == [2, 1]
    assert get.requests[1]["cursor"] == "abc"

    get = FakeApi({"jobs": [himalayas(2)], "nextCursor": "x"}, {"jobs": [himalayas(1)], "nextCursor": "y"})
    assert len(list(api.himalayas_pages(get, 2))) == 2

    get = FakeApi({"data": [arbeitnow(1)], "links": {"next": None}})
    assert len(list(api.arbeitnow_pages(get, 10))) == 1


@pytest.mark.parametrize(
    "response", [{"error": "moved"}, {"jobs": []}, {"jobs": [{"guid": "1", "name": "new format"}]}]
)
def test_changed_api_is_a_loud_error(response):
    with pytest.raises(api.UnexpectedResponse):
        list(api.himalayas_pages(FakeApi(response), 1))


def test_alert_names_the_step_and_the_reason():
    dbt_error = (
        "The dbt CLI process with command\n\n`dbt build`\n\nfailed with exit code `1`.\n\nErrors parsed from dbt logs:\n\n"
        "[\x1b[31mERROR\x1b[0m]: in test unique_jobs_posting_id (models/marts/_marts.yml)"
    )
    text = alerts.failure_text(
        "refresh",
        "42",
        [("marts", alerts.reason(dbt_error)), ("raw", alerts.reason("HTTP 500\nmore"))],
        "http://dagster/",
    )
    assert "• marts: dbt: test unique_jobs_posting_id" in text
    assert "• raw: HTTP 500\n" in text
    assert text.endswith("http://dagster/runs/42")


def test_alert_is_sent_and_never_shows_the_token(monkeypatch):
    config = Settings(telegram_bot_token="SECRET", telegram_chat_id="7")
    sent = []

    def post(url, json, timeout):
        sent.append(json)
        response = requests.Response()
        response.status_code = 200
        return response

    monkeypatch.setattr(alerts.requests, "post", post)
    assert alerts.send(config, "text") is True
    assert sent[0]["chat_id"] == "7"

    def broken(url, json, timeout):
        raise requests.ConnectionError(f"cannot reach {url}")

    monkeypatch.setattr(alerts.requests, "post", broken)
    with pytest.raises(RuntimeError) as error:
        alerts.send(config, "text")
    assert "SECRET" not in str(error.value)
    assert alerts.send(Settings(), "text") is False


def test_process_is_scheduled_with_retries_and_alerts():
    dg.Definitions.validate_loadable(defs)
    schedule = defs.resolve_schedule_def("refresh_schedule")
    assert schedule.default_status == dg.DefaultScheduleStatus.RUNNING
    assert defs.resolve_sensor_def("failure_alert").default_status == dg.DefaultSensorStatus.RUNNING
    graph = defs.resolve_asset_graph()
    dashboard = graph.get(dg.AssetKey("dashboard"))
    assert dg.AssetKey(["marts", "jobs"]) in dashboard.parent_keys
    assert dg.AssetKey(["clean", "postings"]) in graph.get(dg.AssetKey(["ai", "extractions"])).parent_keys


def test_small_changes_are_not_called_a_trend():
    assert compare(60, 400, 20, 400) == (0.1, True)
    assert compare(42, 400, 40, 400) == (0.005, False)
    # The same shares, but too few jobs to be sure.
    assert compare(3, 20, 1, 20) == (0.1, False)
