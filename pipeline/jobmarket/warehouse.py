"""One small interface to DuckDB and PostgreSQL. SQL uses %s for parameters."""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

import duckdb
import psycopg2

from jobmarket.config import Settings


class Warehouse:
    def __init__(self, connection: Any, placeholder: str) -> None:
        self.cursor = connection.cursor()
        self.placeholder = placeholder

    def _execute(self, sql: str, values: Sequence[Any]) -> Any:
        # In DuckDB a cursor is a separate connection with its own transaction, so one cursor is used for everything.
        self.cursor.execute(sql.replace("%s", self.placeholder), list(values))
        return self.cursor

    def run(self, sql: str, values: Sequence[Any] = ()) -> None:
        self._execute(sql, values)

    def rows(self, sql: str, values: Sequence[Any] = ()) -> list[dict[str, Any]]:
        cursor = self._execute(sql, values)
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]

    @contextmanager
    def transaction(self) -> Iterator[None]:
        self.run("begin")
        try:
            yield
        except BaseException:
            self.run("rollback")
            raise
        self.run("commit")


@contextmanager
def connect(config: Settings) -> Iterator[Warehouse]:
    """DuckDB allows one writing process at a time, so connections are short and always closed."""
    if config.warehouse == "duckdb":
        config.data_dir.mkdir(parents=True, exist_ok=True)
        connection: Any = duckdb.connect(str(config.duckdb_path))
        placeholder = "?"
    else:
        connection = psycopg2.connect(
            host=config.postgres_host,
            port=config.postgres_port,
            user=config.postgres_user,
            password=config.postgres_password,
            dbname=config.data_mode,
        )
        connection.autocommit = True
        placeholder = "%s"
    try:
        yield Warehouse(connection, placeholder)
    finally:
        connection.close()
