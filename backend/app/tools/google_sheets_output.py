from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils import google_auth
from app.utils.dtypes import flatten_nested
from app.utils.json_safe import json_safe

BATCH = 5000


class GoogleSheetsOutputNode(BaseNode):
    MANIFEST = {
        "id": "google_sheets_out",
        "name": "Google Sheets Out",
        "description": "Write data to a tab of a Google Sheet. A missing tab is created.",
        "icon": "FileSpreadsheet",
        "category": "cloud",
        "outputs": [],
        "ui_schema": [
            {"field": "spreadsheet_id_or_url", "label": "Sheet Address or ID", "type": "string", "default": "", "placeholder": "https://docs.google.com/spreadsheets/d/..."},
            {"field": "worksheet_name", "label": "Tab", "type": "google_worksheet", "default": "", "placeholder": "First tab"},
            {"field": "write_mode", "label": "How to Write", "type": "select", "default": "Overwrite",
             "options": [{"label": "Replace the tab's contents", "value": "Overwrite"}, {"label": "Add rows at the end", "value": "Append"}]},
            {"field": "auth_help", "type": "help_text", "content": "Sign in with the cloud button in the top bar. With a service account, "
                                                                      "also share the sheet with the email address in its key file, as an editor."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        if not self.text("spreadsheet_id_or_url"):
            raise ConfigurationError("Paste the address of a Google Sheet.")
        sheet_id, tab = google_auth.spreadsheet_id(self.text("spreadsheet_id_or_url")), self.text("worksheet_name")
        flat = flatten_nested(df)
        if (flat.height + 1) * max(flat.width, 1) > 10_000_000:
            raise ConfigurationError("A Google Sheet holds at most 10 million cells and this data has more.")
        # Numbers stay numbers. RAW stops text such as "=1+1" from turning into a formula.
        rows = [["" if v is None else json_safe(v) if json_safe(v) is not None else "" for v in row] for row in flat.iter_rows()]
        try:
            book = google_auth.client().open_by_key(sheet_id)
            sheet = self._tab(book, tab, flat)
            if self.text("write_mode", "Overwrite") == "Append":
                header = sheet.row_values(1)
                if header:
                    extra = [c for c in flat.columns if c not in header]
                    if extra:
                        raise ConfigurationError(f"Can't add rows: the tab has no column for {', '.join(extra)}.")
                    at = {c: i for i, c in enumerate(flat.columns)}
                    rows = [[row[at[h]] if h in at else "" for h in header] for row in rows]
                else:
                    rows = [flat.columns] + rows
                for start in range(0, len(rows), BATCH):
                    self.check_cancelled()
                    sheet.append_rows(rows[start:start + BATCH], value_input_option="RAW", table_range="A1")
            else:
                rows = [flat.columns] + rows
                sheet.resize(rows=max(sheet.row_count, len(rows)), cols=max(sheet.col_count, flat.width))
                # New values go in first and leftovers are cleared last, so a failure never leaves an empty tab.
                for start in range(0, len(rows), BATCH):
                    self.check_cancelled()
                    sheet.update(values=rows[start:start + BATCH], range_name=f"A{start + 1}", value_input_option="RAW")
                sheet.batch_clear(self._leftovers(sheet, len(rows), flat.width))
        except ConfigurationError:
            raise
        except Exception as exc:
            raise RuntimeError(google_auth.explain(exc)) from exc
        self.log(f"Wrote {df.height:,} rows to '{sheet.title}'.")
        return df

    @staticmethod
    def _tab(book: Any, tab: str, df: pl.DataFrame) -> Any:
        if not tab:
            return book.sheet1
        for sheet in book.worksheets():
            if sheet.title == tab:
                return sheet
        return book.add_worksheet(title=tab, rows=df.height + 1, cols=max(df.width, 1))

    @staticmethod
    def _leftovers(sheet: Any, rows: int, cols: int) -> list:
        from gspread.utils import rowcol_to_a1
        ranges = []
        if sheet.row_count > rows:
            ranges.append(f"A{rows + 1}:{rowcol_to_a1(sheet.row_count, sheet.col_count)}")
        if sheet.col_count > cols:
            ranges.append(f"{rowcol_to_a1(1, cols + 1)}:{rowcol_to_a1(rows, sheet.col_count)}")
        return ranges
