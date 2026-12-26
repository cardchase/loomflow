from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import is_numeric


class OutliersNode(BaseNode):
    MANIFEST = {
        "id": "outliers", "name": "Find Outliers", "category": "quality", "icon": "ScanSearch",
        "description": "Spot values far from the rest, such as typing errors or unusual payments. O holds them, N holds the normal rows.",
        "outputs": [{"id": "normal", "label": "Normal", "short": "N"}, {"id": "outlier", "label": "Outliers", "short": "O"}],
        "ui_schema": [
            {"field": "columns", "type": "column_multi_select", "label": "Number Columns", "default": []},
            {"field": "method", "type": "select", "label": "Method", "default": "iqr",
             "options": [{"label": "Outside the box plot whiskers (IQR)", "value": "iqr"}, {"label": "Far from the average (z-score)", "value": "zscore"},
                         {"label": "Far from the median (robust z-score)", "value": "mad"}]},
            {"field": "limit", "type": "number", "label": "Limit", "default": None, "min": 0, "placeholder": "Usual: 1.5 for IQR, 3 for z-score, 3.5 for robust"},
            {"field": "group_by", "type": "column_multi_select", "label": "Compare Inside Each", "default": []},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        df = self.input_frame(inputs)
        cols, groups, method = self.columns("columns"), self.columns("group_by"), self.text("method", "iqr")
        if not cols:
            raise ConfigurationError("Choose at least one number column.")
        self.require_columns(df, cols + groups)
        limit = self.number("limit", {"iqr": 1.5, "zscore": 3, "mad": 3.5}.get(method, 3), minimum=0)
        over = (lambda e: e.over(groups)) if groups else (lambda e: e)
        flags = []
        for col in cols:
            if not is_numeric(df.schema[col]):
                raise ConfigurationError(f"'{col}' is not a number.")
            c = pl.col(col).cast(pl.Float64)
            if method == "iqr":
                low, high = over(c.quantile(.25, "linear")), over(c.quantile(.75, "linear"))
                test = (c < low - limit * (high - low)) | (c > high + limit * (high - low))
            elif method == "zscore":
                test = (c - over(c.mean())).abs() > limit * over(c.std())
            else:
                centre = over(c.median())
                spread = over((c - c.median()).abs().median())
                test = 0.6745 * (c - centre).abs() > limit * spread
            flags.append(test.fill_null(False).alias(col))
        marks = df.select(flags)
        any_mark = marks.select(pl.any_horizontal(pl.all()).alias("m"))["m"]
        why = marks.select(pl.concat_str([pl.when(pl.col(c)).then(pl.lit(c)) for c in cols], separator=", ", ignore_nulls=True).alias("w"))["w"]
        for col in cols:
            self.log(f"{col}: {int(marks[col].sum()):,} outliers.")
        return {"normal": df.filter(~any_mark), "outlier": df.with_columns(why.alias("Outlier_In")).filter(any_mark)}
