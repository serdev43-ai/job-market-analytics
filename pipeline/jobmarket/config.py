import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT = Path(__file__).parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_ignore_empty=True)

    # demo: fictional postings from the repository. live: real APIs. The two never share a database.
    data_mode: Literal["demo", "live"] = "demo"
    warehouse: Literal["duckdb", "postgres"] = "duckdb"
    data_dir: Path = Path("/data")
    demo_dir: Path = Path("/demo")
    published_dir: Path = Path("/published")

    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_user: str = "jobs"
    postgres_password: str = "jobs"

    llm_driver: Literal["mock", "claude"] = "mock"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-5-5"
    # The most new postings one run may send to the model. The rest waits for the next run.
    ai_max_postings: int = 200

    # How far back the first live run looks, and how many pages one run may read from one source.
    first_load_days: int = 7
    max_pages: int = 25

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    dagster_url: str = "http://localhost:8092"

    @property
    def duckdb_path(self) -> Path:
        return self.data_dir / f"{self.data_mode}.duckdb"


@lru_cache
def settings() -> Settings:
    return Settings()


def dbt_environment(config: Settings, extractor: str) -> dict[str, str]:
    """What profiles.yml and the models read, so that Python and dbt always use the same database."""
    return {
        "WAREHOUSE": config.warehouse,
        "DUCKDB_PATH": str(config.duckdb_path),
        "POSTGRES_HOST": config.postgres_host,
        "POSTGRES_PORT": str(config.postgres_port),
        "POSTGRES_USER": config.postgres_user,
        "POSTGRES_PASSWORD": config.postgres_password,
        "POSTGRES_DB": config.data_mode,
        "EXTRACTOR": extractor,
        "PATH": os.environ.get("PATH", ""),
    }
