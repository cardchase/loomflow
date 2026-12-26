from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class FrequencyTableNode(BaseNode):
    MANIFEST = {
        "id": "frequency_table", "name": "Frequency Table", "category": "investigation", "icon": "TableProperties",
        "description": "Count how often each value appears, with percentages.",
        "ui_schema": [{"field": "columns", "type": "column_multi_select", "label": "Columns", "default": [], "help": "Each column gets its own list."},
                      {"field": "limit", "type": "number", "label": "Values to Show per Column", "default": 100, "min": 1}],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols = self.columns("columns")
        if not cols:
            raise ConfigurationError("Choose at least one column.")
        self.require_columns(df, cols)
        limit, parts = int(self.number("limit", 100, minimum=1)), []
        for col in cols:
            counts = df.group_by(pl.col(col).cast(pl.String).alias("Value"), maintain_order=True).agg(pl.len().cast(pl.Int64).alias("Count")).sort("Count", descending=True, maintain_order=True)
            if counts.height > limit:
                self.log(f"'{col}' has {counts.height:,} values. Showing the {limit} most common.")
            parts.append(counts.with_columns(pl.lit(col).alias("Column"), (pl.col("Count") / df.height * 100).round(2).alias("Percent"),
                                             (pl.col("Count").cum_sum() / df.height * 100).round(2).alias("Cumulative_Percent")).head(limit))
        return pl.concat(parts).select("Column", "Value", "Count", "Percent", "Cumulative_Percent")
