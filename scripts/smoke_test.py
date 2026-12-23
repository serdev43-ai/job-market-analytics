#!/usr/bin/env python3
"""End-to-end check of a running demo: the dashboard, the first run in Dagster and a second run. Needs only Python."""

import json
import os
import sys
import time
import urllib.request

WEB = f"http://localhost:{os.environ.get('APP_PORT') or '8091'}"
DAGSTER = f"http://localhost:{os.environ.get('DAGSTER_PORT') or '8092'}"


def get(url):
    with urllib.request.urlopen(url, timeout=20) as response:
        return response.read().decode()


def graphql(query, **variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    request = urllib.request.Request(f"{DAGSTER}/graphql", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit(f"FAIL: {answer['errors'][0]['message']}")
    return answer["data"]


def main():
    if '<div id="app">' not in get(WEB):
        sys.exit("FAIL: the page does not open")
    before = json.loads(get(f"{WEB}/data/dashboard.json"))
    if before["totals"]["jobs"] < 500 or not before["enough_history"] or len(before["directions"]) < 10:
        sys.exit(f"FAIL: unexpected data: {before['totals']}")
    print(f"OK: the dashboard shows {before['totals']['jobs']} jobs")

    repositories = graphql(
        "{ repositoriesOrError { ... on RepositoryConnection { nodes { name location { name }"
        " schedules { name scheduleState { status } } sensors { name sensorState { status } } } } } }"
    )["repositoriesOrError"]["nodes"]
    repository = repositories[0]
    states = {item["name"]: item["scheduleState"]["status"] for item in repository["schedules"]}
    states |= {item["name"]: item["sensorState"]["status"] for item in repository["sensors"]}
    if states != {"refresh_schedule": "RUNNING", "failure_alert": "RUNNING"}:
        sys.exit(f"FAIL: the schedule or the alert is off: {states}")
    print("OK: the schedule and the failure alert are on")

    # The scheduler takes the run from the queue, so this checks it as well.
    selector = {
        "repositoryName": repository["name"],
        "repositoryLocationName": repository["location"]["name"],
        "pipelineName": "refresh",
    }
    started = graphql(
        "mutation($p: ExecutionParams!) { launchPipelineExecution(executionParams: $p)"
        " { __typename ... on LaunchRunSuccess { run { runId } } ... on PythonError { message } } }",
        p={"selector": selector, "mode": "default"},
    )["launchPipelineExecution"]
    if started["__typename"] != "LaunchRunSuccess":
        sys.exit(f"FAIL: the run did not start: {started}")
    run_id = started["run"]["runId"]
    status = ""
    for _ in range(90):
        status = graphql("query($id: ID!) { runOrError(runId: $id) { ... on Run { status } } }", id=run_id)["runOrError"]["status"]
        if status in ("SUCCESS", "FAILURE", "CANCELED"):
            break
        time.sleep(2)
    if status != "SUCCESS":
        sys.exit(f"FAIL: the second run ended as {status}")
    after = json.loads(get(f"{WEB}/data/dashboard.json"))
    if after["totals"] != before["totals"] or after["updated_at"] <= before["updated_at"]:
        sys.exit("FAIL: the second run changed the numbers or did not update the dashboard")
    print("OK: the second run found nothing new and updated the dashboard")


if __name__ == "__main__":
    main()
