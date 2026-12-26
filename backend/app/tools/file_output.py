from typing import Any, Dict

import polars as pl

from app.paths import resolve_output
from app.tools.base import BaseNode, ConfigurationError
from app.utils.writers import HTML_COLUMN, match_extension, write_file


class FileOutputNode(BaseNode):
    """Writes files through app/utils/writers.py. Add a new format there and every output tool gets it."""

    MANIFEST = {
        "id": "fileOutput",
        "name": "File Output",
        "category": "inout",
        "icon": "Save",
        "description": "Save data as CSV, Excel, Parquet, JSON, Avro, Arrow or HTML. Charts and reports are saved as a web page.",
        "outputs": [],
        "ui_schema": [
            {"field": "saveFile", "type": "boolean", "label": "Write to disk when the workflow runs", "default": True},
            {"field": "outputPath", "type": "save_file", "label": "File Name or Path", "default": "output.csv",
             "help": "A name on its own is saved in backend/outputs."},
            {"field": "outputFormat", "type": "select", "label": "Format",
             "options": ["csv", "excel", "parquet", "json", "jsonl", "arrow", "avro", "html"], "default": "csv"},
            {"field": "writeMode", "type": "select", "label": "If the File Exists", "default": "overwrite",
             "options": [{"label": "Replace it", "value": "overwrite"}, {"label": "Add rows to it", "value": "append"}]},
            {"field": "sheetName", "type": "string", "label": "Sheet Name", "default": "Sheet1", "show_if": {"outputFormat": ["excel"]}},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        name = self.text("outputPath")
        if not name:
            raise ConfigurationError("Enter a file name to save to.")
        fmt = self.text("outputFormat", "csv").lower()
        if HTML_COLUMN in df.columns and fmt != "html":
            self.log("The incoming data is a chart or report, so it is saved as HTML.")
            fmt = "html"
        path = match_extension(resolve_output(name), fmt)
        if not self.flag("saveFile", True):
            self.log(f"Nothing was written. Turn on 'Write to disk' to save to {path}.")
            return df
        write_file(df, path, fmt, self.text("writeMode", "overwrite").lower(), self.text("sheetName", "Sheet1"), self.log)
        self.log(f"Saved {df.height:,} rows and {df.width} columns to {path}")
        return df
