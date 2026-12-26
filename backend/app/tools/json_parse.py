import json
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.readers import frame_from_json


class JSONParseNode(BaseNode):
    MANIFEST = {
        "id": "json_parse", "name": "JSON Parse", "category": "parse", "icon": "Braces",
        "description": "Turn a column of JSON text into real columns. A list inside the JSON gives one row per item.",
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "JSON Column", "default": "", "required": True},
            {"field": "path", "type": "string", "label": "Path to the Data", "default": "", "placeholder": "e.g. data.items", "help": "Leave empty to use the whole value."},
            {"field": "flatten", "type": "boolean", "label": "Give nested values their own columns", "default": True},
            {"field": "keep_original", "type": "boolean", "label": "Keep the JSON column", "default": False},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column = self.text("column")
        if not column:
            raise ConfigurationError("Choose the column that holds JSON.")
        self.require_columns(df, [column])
        steps = [s for s in self.text("path").replace("[", ".").replace("]", "").split(".") if s]
        records, rows, bad = [], [], 0
        for i, raw in enumerate(df[column].to_list()):
            try:
                value = json.loads(raw) if isinstance(raw, str) and raw.strip() else raw
                for step in steps:
                    value = value[int(step)] if isinstance(value, list) else value.get(step) if isinstance(value, dict) else None
            except (ValueError, IndexError):
                value, bad = None, bad + 1
            for item in value if isinstance(value, list) and value else [value]:
                item = item if isinstance(item, dict) else {} if item is None or isinstance(item, list) and not item else {"value": item}
                records.append(self._flat(item) if self.flag("flatten", True) else item)
                rows.append(i)
        if bad:
            self.log(f"Warning: {bad:,} rows could not be read as JSON and are empty.")
        parsed = frame_from_json(records) if any(records) else pl.DataFrame()
        rest = df[pl.Series(rows, dtype=pl.UInt32)] if rows else df
        rest = rest if self.flag("keep_original") else rest.drop(column)
        taken = set(rest.columns)
        parsed = parsed.rename({c: f"{column}_{c}" for c in parsed.columns if c in taken})
        return pl.concat([rest, parsed], how="horizontal") if parsed.width else rest

    def _flat(self, value: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for key, item in value.items():
            if isinstance(item, dict) and item:
                out.update(self._flat(item, f"{prefix}{key}."))
            else:
                out[prefix + key] = item
        return out
