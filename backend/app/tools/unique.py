from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode


class UniqueNode(BaseNode):
    MANIFEST = {
        "id": "unique",
        "name": "Unique",
        "category": "prep",
        "icon": "Fingerprint",
        "description": "Separate the first row of each kind (U) from its duplicates (D).",
        "outputs": [{"id": "unique", "label": "Unique", "short": "U"}, {"id": "duplicate", "label": "Duplicates", "short": "D"}],
        "ui_schema": [
            {"field": "columns", "label": "Columns That Must Be Unique", "type": "column_multi_select", "default": [], "help": "Leave empty to compare whole rows."},
            {"field": "keep", "label": "Row to Keep", "type": "select", "default": "first",
             "options": [{"label": "The first", "value": "first"}, {"label": "The last", "value": "last"}, {"label": "Any", "value": "any"},
                         {"label": "None: drop every repeated value", "value": "none"}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        df = self.input_frame(inputs)
        subset = self.columns("columns") or df.columns
        self.require_columns(df, subset)
        if not df.width:
            return {"unique": df, "duplicate": df}
        key = pl.struct(subset)
        keep = {"last": key.is_last_distinct(), "none": key.is_unique()}.get(self.text("keep", "first"), key.is_first_distinct())
        mask = df.select(keep.alias("m"))["m"]
        return {"unique": df.filter(mask), "duplicate": df.filter(~mask)}
