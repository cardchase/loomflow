from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode
from app.utils.semantic_profiler import infer_types


class AutoFieldNode(BaseNode):
    MANIFEST = {
        "id": "auto_field", "name": "Auto Field", "category": "prep", "icon": "Wand",
        "description": "Find the best type for text columns: numbers, dates, money, percentages or true/false. IDs with leading zeros stay text.",
        "ui_schema": [{"field": "columns", "type": "column_multi_select", "label": "Columns", "default": [], "help": "Leave empty for all of them."}],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols = self.columns("columns")
        self.require_columns(df, cols)
        out, self._semantic_metadata, notes = infer_types(df, [c for c in df.columns if cols and c not in cols])
        for note in notes:
            self.log(note)
        changed = [f"{c} ({df.schema[c]} to {out.schema[c]})" for c in df.columns if df.schema[c] != out.schema[c]]
        self.log("Changed: " + ", ".join(changed) if changed else "Every column already has the best type.")
        return out
