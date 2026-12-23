"""The first run, so that the dashboard is not empty after "docker compose up". Later runs belong to the schedule."""

import sys

import dagster as dg

from jobmarket.config import settings
from jobmarket.definitions import defs, extractor


def main() -> int:
    config = settings()
    # A changed mode, database or model needs a new dashboard, an ordinary restart does not.
    marker = config.published_dir / "configuration"
    configuration = f"{config.data_mode} {config.warehouse} {extractor.version}"
    if (config.published_dir / "dashboard.json").exists() and marker.exists() and marker.read_text() == configuration:
        print("The dashboard is already built")
        return 0
    result = defs.resolve_job_def("refresh").execute_in_process(
        instance=dg.DagsterInstance.get(), raise_on_error=False, tags={"started_by": "setup"}
    )
    if result.success:
        marker.write_text(configuration)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
