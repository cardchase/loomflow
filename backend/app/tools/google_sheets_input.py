import io
from typing import Any, Dict
from urllib.parse import quote

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils import google_auth
from app.utils.http import TIMEOUT, session
from app.utils.readers import frame_from_rows, parse_delimited
from app.utils.semantic_profiler import infer_types


class GoogleSheetsInputNode(BaseNode):
    MANIFEST = {
        "id": "google_sheets_in",
        "name": "Google Sheets In",
        "description": "Read a tab of a Google Sheet. Sheets open to anyone with the link need no sign-in.",
        "icon": "Table",
        "category": "cloud",
        "inputs": [],
        "ui_schema": [
            {"field": "spreadsheet_id_or_url", "label": "Sheet Address or ID", "type": "string", "default": "", "placeholder": "https://docs.google.com/spreadsheets/d/..."},
            {"field": "worksheet_name", "label": "Tab", "type": "google_worksheet", "default": "", "placeholder": "First tab"},
            {"field": "has_header", "label": "First row holds column names", "type": "boolean", "default": True},
            {"field": "auth_help", "type": "help_text", "content": "For a private sheet, sign in with the cloud button in the top bar. With a service account, "
                                                                      "also share the sheet with the email address in its key file."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        if not self.text("spreadsheet_id_or_url"):
            raise ConfigurationError("Paste the address of a Google Sheet.")
        sheet_id = google_auth.spreadsheet_id(self.text("spreadsheet_id_or_url"))
        tab = self.text("worksheet_name")
        if google_auth.credentials() is None:
            return self._public(sheet_id, tab)
        try:
            book = google_auth.client().open_by_key(sheet_id)
            sheet = book.worksheet(tab) if tab else book.sheet1
            rows = sheet.get_all_values()
        except Exception as exc:
            if type(exc).__name__ == "WorksheetNotFound":
                raise ConfigurationError(f"There is no tab called '{tab}' in this sheet.")
            raise RuntimeError(google_auth.explain(exc)) from exc
        df = frame_from_rows([[c if c != "" else None for c in r] for r in rows], self.flag("has_header", True))
        df, self._semantic_metadata, notes = infer_types(df)
        for note in notes:
            self.log(note)
        self.log(f"Read {df.height:,} rows from '{sheet.title}'.")
        return df

    def _public(self, sheet_id: str, tab: str) -> pl.DataFrame:
        self.log("Not signed in, so trying the sheet as a public one.")
        base = f"https://docs.google.com/spreadsheets/d/{sheet_id}"
        url = f"{base}/gviz/tq?tqx=out:csv&headers=1&sheet={quote(tab)}" if tab else f"{base}/export?format=csv"
        reply = session().get(url, timeout=TIMEOUT)
        if reply.status_code >= 400 or "text/csv" not in reply.headers.get("Content-Type", ""):
            raise RuntimeError("This sheet is private. Sign in with the cloud button in the top bar, or share it with anyone who has the link.")
        text = io.TextIOWrapper(io.BytesIO(reply.content), encoding="utf-8-sig").read()
        df, self._semantic_metadata = parse_delimited(text, {"csvDelimiter": ",", "csvHeader": self.flag("has_header", True)}, self.log)
        return df
