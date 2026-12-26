import time
from typing import Any, Dict

import polars as pl
from sqlalchemy.engine import URL

from app.tools.base import BaseNode, CancelledError, ConfigurationError, SecurityError
from app.utils.db import APPEND, CLEAR, CREATE, REPLACE, UPDATE, UPSERT, build_url, connection_fields, friendly, write_table


class DatabaseOutputExecutor(BaseNode):
    MANIFEST = {
        "id": "databaseOutput",
        "name": "DB-Out",
        "description": "Write data to a table in PostgreSQL, MySQL, SQL Server, Oracle or SQLite.",
        "icon": "DatabaseZap",
        "category": "inout",
        "outputs": [],
        "ui_schema": connection_fields(["PostgreSQL", "MySQL", "Microsoft SQL Server", "SQLite (Local File)", "Oracle"]) + [
            {"field": "table_name", "label": "Table", "type": "string", "default": "", "placeholder": "orders, or sales.orders"},
            {"field": "write_mode", "label": "How to Write", "type": "select", "default": APPEND,
             "options": [{"label": "Add rows (creates the table if needed)", "value": APPEND}, {"label": "Create a new table, stop if it exists", "value": CREATE},
                         {"label": "Replace all rows, keep the table", "value": CLEAR}, {"label": "Drop the table and create it again", "value": REPLACE},
                         {"label": "Update matching rows only", "value": UPDATE}, {"label": "Update matching rows, add new ones", "value": UPSERT}]},
            {"field": "primary_keys", "label": "Key Columns", "type": "column_multi_select", "default": [], "show_if": {"write_mode": [UPDATE, UPSERT]},
             "help": "The columns that identify a row."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        table = self.text("table_name")
        if not table:
            raise ConfigurationError("Enter a table name.")
        url = build_url(self, reading=False)
        if not isinstance(url, URL):
            raise ConfigurationError("Writing to Access is not supported. Use SQLite, or save an Excel or CSV file.")
        self.log(f"Connecting to {url.render_as_string(hide_password=True)}")
        started = time.time()
        try:
            write_table(url, table, df, self.text("write_mode", APPEND), self.columns("primary_keys"), self.log, self.check_cancelled)
        except (ConfigurationError, SecurityError, CancelledError):
            raise
        except Exception as exc:
            raise RuntimeError(f"Nothing was written. Database error: {friendly(exc, url)}") from exc
        self.log(f"Wrote {df.height:,} rows to '{table}' in {time.time() - started:.2f}s.")
        return df
