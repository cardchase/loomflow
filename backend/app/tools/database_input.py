import time
from typing import Any, Dict

import polars as pl
from sqlalchemy.engine import URL

from app.tools.base import BaseNode, CancelledError, ConfigurationError, SecurityError
from app.utils.db import DIALECTS, build_url, check_read_only, connection_fields, friendly, read_access, read_query


class DatabaseInputExecutor(BaseNode):
    MANIFEST = {
        "id": "databaseInput",
        "name": "DB-In",
        "description": "Read the result of an SQL query from PostgreSQL, MySQL, SQL Server, Oracle, SQLite or Access.",
        "icon": "Database",
        "category": "inout",
        "inputs": [],
        "ui_schema": connection_fields(list(DIALECTS)) + [
            {"field": "query", "label": "SQL Query", "type": "code", "language": "sql", "default": "", "placeholder": "SELECT * FROM customers"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        query = self.text("query")
        if not query:
            raise ConfigurationError("Enter an SQL query, for example SELECT * FROM customers")
        query = check_read_only(query)
        url = build_url(self, reading=True)
        started = time.time()
        if not isinstance(url, URL):
            df = read_access(url[1], query)
        else:
            self.log(f"Connecting to {url.render_as_string(hide_password=True)}")
            try:
                df = read_query(url, query, self.log, self.check_cancelled)
            except (ConfigurationError, SecurityError, CancelledError):
                raise
            except Exception as exc:
                raise RuntimeError(f"Database error: {friendly(exc, url)}") from exc
        self.log(f"Read {df.height:,} rows in {time.time() - started:.2f}s.")
        return df
