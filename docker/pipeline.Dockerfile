FROM python:3.14-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/venv UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy \
    PATH=/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONPATH=/app \
    DO_NOT_TRACK=1 DBT_SEND_ANONYMOUS_USAGE_STATS=false RUNTIME__DLTHUB_TELEMETRY=false \
    DAGSTER_HOME=/dagster DBT_PROFILES_DIR=/app/dbt HOME=/tmp
WORKDIR /app
COPY pipeline/pyproject.toml pipeline/uv.lock ./
RUN uv sync --frozen --no-dev --no-cache

# Linter, tests and evaluation.
FROM base AS test
RUN uv sync --frozen --no-cache
COPY pipeline/ ./
COPY demo/ /demo/
COPY eval/ /eval/

FROM base AS runtime
COPY pipeline/ ./
COPY demo/ /demo/
COPY docker/dagster.yaml /dagster/dagster.yaml
# dbt reads the project once here, so the services start faster.
RUN dbt parse --quiet --project-dir dbt \
    && useradd --system --uid 1000 app \
    && mkdir -p /data /published \
    && chown -R app /data /published /dagster /app/dbt
USER app
