from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode
from app.utils.readers import parse_delimited


class TextInputNode(BaseNode):
    MANIFEST = {
        "id": "textInput",
        "name": "Text Input",
        "category": "inout",
        "icon": "Type",
        "description": "Type or paste a small table, for example cells copied from Excel.",
        "inputs": [],
        "ui_schema": [
            {"field": "textContent", "type": "textarea", "label": "Data", "default": "", "placeholder": "name,city\nAnn,Paris\nBob,Rome"},
            {"field": "delimiter", "type": "select", "label": "Delimiter", "default": "auto",
             "options": [{"label": "Detect automatically", "value": "auto"}, {"label": "Tab", "value": "\\t"}, {"label": "Comma ,", "value": ","},
                         {"label": "Semicolon ;", "value": ";"}, {"label": "Pipe |", "value": "|"}]},
            {"field": "has_header", "type": "boolean", "label": "First row holds column names", "default": True},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        content = str(self.param("textContent", ""))
        if not content.strip():
            self.log("There is no text yet.")
            return pl.DataFrame()
        df, meta = parse_delimited(content.strip("\r\n"), {
            "csvDelimiter": self.param("delimiter", "auto"), "csvHeader": self.flag("has_header", True)}, self.log)
        self._semantic_metadata = meta
        return df
