from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.tools.unpivot import unpivot


class TransposeNode(BaseNode):
    MANIFEST = {
        "id": "transpose",
        "name": "Transpose",
        "category": "transform",
        "icon": "LayoutGrid",
        "description": "List every cell as a row with its column name and value. Pick key columns to repeat them on each row.",
        "ui_schema": [
            {"field": "id_vars", "type": "column_multi_select", "label": "Key Columns to Keep", "default": [], "help": "Without a key, each row gets a Record_ID."},
            {"field": "value_vars", "type": "column_multi_select", "label": "Columns to Transpose", "default": [], "help": "Leave empty for all the others."},
            {"field": "variable_name", "type": "string", "label": "Name for the Header Column", "default": "Header"},
            {"field": "value_name", "type": "string", "label": "Name for the Value Column", "default": "Value"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        if not df.width:
            raise ConfigurationError("The incoming data has no columns to transpose.")
        keys = self.columns("id_vars")
        values = self.columns("value_vars") or [c for c in df.columns if c not in keys]
        if not keys and df.height > 1:
            df = df.with_columns(pl.format("Record_{}", pl.int_range(1, pl.len() + 1)).alias("Record_ID"))
            keys, values = ["Record_ID"], [v for v in values if v != "Record_ID"]
        return unpivot(self, df, keys, values, self.text("variable_name") or "Header", self.text("value_name") or "Value")
