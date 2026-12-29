from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import exact, is_numeric

MAX_COLUMNS = 2000


class PivotNode(BaseNode):
    MANIFEST = {
        "id": "pivot",
        "name": "Pivot",
        "category": "transform",
        "icon": "ArrowLeftRight",
        "description": "Turn the values of a column into new columns (long to wide, or cross tab).",
        "ui_schema": [
            {"field": "index", "type": "column_multi_select", "label": "Group By", "default": [], "help": "One row per combination of these. Leave empty for a single row."},
            {"field": "columns", "type": "column_select", "label": "New Column Headers", "default": "", "required": True},
            {"field": "values", "type": "column_select", "label": "Values for New Columns", "default": "", "required": True},
            {"field": "aggregate_function", "type": "select", "label": "If Several Values Meet",
             "options": ["sum", "mean", "median", "count", "min", "max", "first", "last", "concat"], "default": "sum"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        index, header, values = self.columns("index"), self.text("columns"), self.text("values")
        method = self.text("aggregate_function", "sum")
        if not header or not values:
            raise ConfigurationError("Choose the column for new headers and the column for their values.")
        self.require_columns(df, index + [header, values])
        if header in index:
            raise ConfigurationError(f"'{header}' can't be both a group and a header.")
        if method in ("sum", "mean", "median") and not is_numeric(df.schema[values]) and df.schema[values] != pl.Boolean:
            raise ConfigurationError(f"'{values}' is not a number, so its {method} can't be worked out. Use first, count or concat.")
        distinct = df[header].n_unique()
        if distinct > MAX_COLUMNS:
            raise ConfigurationError(f"'{header}' has {distinct:,} different values, which would make too many columns.")

        value = pl.col("__value")
        agg = {"concat": value.cast(pl.String).drop_nulls().str.join(", "), "count": value.count(), "first": value.first(ignore_nulls=False),
               "last": value.last(ignore_nulls=False)}.get(method) if method in ("concat", "count", "first", "last") else \
            exact(value, df.schema[values], lambda v: v.sum()) if method == "sum" else getattr(value, method)()
        headers = pl.col(header).cast(pl.String).fill_null("null").alias("__header")
        keys = index or ["__all"]
        work = df.select([pl.col(c) for c in index] + ([] if index else [pl.lit(1).alias("__all")]) + [headers, pl.col(values).alias("__value")])
        grouped = work.group_by(keys + ["__header"], maintain_order=True).agg(agg.alias("__value"))
        result = grouped.pivot(on="__header", index=keys, values="__value", aggregate_function="first", maintain_order=True)
        return result if index else result.drop("__all")
