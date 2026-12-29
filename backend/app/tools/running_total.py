from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import exact, is_numeric, wide


class RunningTotalNode(BaseNode):
    MANIFEST = {
        "id": "running_total", "name": "Running Total", "category": "transform", "icon": "TrendingUp",
        "description": "Add up as you go down the rows. Also moving averages and share of the total.",
        "ui_schema": [
            {"field": "columns", "type": "column_multi_select", "label": "Number Columns", "default": []},
            {"field": "method", "type": "select", "label": "Work Out", "default": "sum",
             "options": [{"label": "Running total", "value": "sum"}, {"label": "Moving average", "value": "average"}, {"label": "Percent of total", "value": "percent"},
                         {"label": "Change from the row above", "value": "change"}, {"label": "Percent change from the row above", "value": "percent_change"}]},
            {"field": "window", "type": "number", "label": "Rows in the Average", "default": 3, "min": 1, "show_if": {"method": ["average"]}},
            {"field": "group_by", "type": "column_multi_select", "label": "Start Again for Each", "default": []},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols, groups, method = self.columns("columns"), self.columns("group_by"), self.text("method", "sum")
        if not cols:
            raise ConfigurationError("Choose at least one number column.")
        self.require_columns(df, cols + groups)
        for col in cols:
            if not is_numeric(df.schema[col]):
                raise ConfigurationError(f"'{col}' is not a number.")
        window = int(self.number("window", 3, minimum=1))
        make = {
            "sum": (lambda c: c.fill_null(0).cum_sum(), "RunTot_"), "average": (lambda c: c.rolling_mean(window, min_samples=1), "MovAvg_"),
            "percent": (lambda c: c / pl.when(c.sum() != 0).then(c.sum()), "Pct_"), "change": (lambda c: c.diff(), "Change_"),
            "percent_change": (lambda c: c / pl.when(c.shift(1) != 0).then(c.shift(1)) - 1, "PctChange_")}
        if method not in make:
            raise ConfigurationError(f"Unknown method '{method}'.")
        fn, prefix = make[method]
        exprs = [exact(pl.col(c), df.schema[c], fn) if method in ("sum", "change") else
                 fn(pl.col(c).cast(pl.Float64) if method in ("percent", "percent_change", "average") else wide(pl.col(c), df.schema[c])) for c in cols]
        if method in ("percent", "percent_change"):
            self._semantic_metadata = {prefix + c: "percentage" for c in cols}
        return df.with_columns([(e.over(groups) if groups else e).alias(prefix + c) for e, c in zip(exprs, cols)])
