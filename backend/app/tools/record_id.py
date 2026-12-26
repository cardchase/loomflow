from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode


class RecordIDNode(BaseNode):
    MANIFEST = {
        "id": "record_id",
        "name": "Record ID",
        "category": "prep",
        "icon": "Hash",
        "description": "Number the rows.",
        "ui_schema": [
            {"field": "column_name", "type": "string", "label": "Column Name", "default": "RecordID"},
            {"field": "starting_value", "type": "number", "label": "Start At", "default": 1},
            {"field": "group_by", "type": "column_multi_select", "label": "Restart for Each", "default": [], "help": "Optional. Numbering starts again for each group."},
            {"field": "position", "type": "select", "label": "Place the Column", "default": "first",
             "options": [{"label": "First", "value": "first"}, {"label": "Last", "value": "last"}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        name = self.text("column_name") or "RecordID"
        groups = self.columns("group_by")
        self.require_columns(df, groups)
        number = pl.int_range(pl.len(), dtype=pl.Int64)
        number = (number.over(groups) if groups else number) + int(self.number("starting_value", 1))
        others = [c for c in df.columns if c != name]
        order = [name, *others] if self.text("position", "first") == "first" else [*others, name]
        return df.with_columns(number.alias(name)).select(order)
