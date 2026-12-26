from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode
from app.tools.field_info import distinct
from app.utils.dtypes import cast_expr, is_numeric, is_string

SCHEMA = {"Column": pl.String, "Type": pl.String, "Null_Count": pl.Int64, "Null_Percentage": pl.Float64, "Valid_Count": pl.Int64,
          "Valid_Percentage": pl.Float64, "Distinct_Count": pl.Int64, "Blank_Count": pl.Int64, "Min": pl.String, "Max": pl.String,
          "Mean": pl.Float64, "Median": pl.Float64, "Std_Dev": pl.Float64, "Most_Common": pl.String}


class DataProfilerNode(BaseNode):
    MANIFEST = {
        "id": "data_profiler",
        "name": "Data Profiler",
        "category": "investigation",
        "icon": "Activity",
        "description": "Check data quality: gaps, distinct values, range, average and the most common value of each column.",
        "ui_schema": [],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        rows = []
        for name in df.columns:
            self.check_cancelled()
            s = df[name]
            nulls, total = s.null_count(), df.height
            percent = lambda n: round(n / total * 100, 2) if total else 0.0
            low = high = common = None
            valid = s.drop_nulls()
            if valid.len() and not s.dtype.is_nested():
                as_text = lambda v: pl.select(cast_expr(pl.lit(v, dtype=s.dtype), s.dtype, pl.String)).item()
                low, high = as_text(valid.min()), as_text(valid.max())
                counts = valid.value_counts(sort=True)
                common = as_text(counts[name][0]) if counts.height < total or total == 1 else None
            number = is_numeric(s.dtype) and valid.len() > 0
            stat = lambda f: round(float(f), 6) if number and f is not None else None
            rows.append((name, str(s.dtype), nulls, percent(nulls), total - nulls, percent(total - nulls), distinct(s),
                         int((valid.cast(pl.String).str.strip_chars() == "").sum()) if is_string(s.dtype) else 0, low, high,
                         stat(valid.mean() if number else None), stat(valid.median() if number else None),
                         stat(valid.std() if number else None), common))
        return pl.DataFrame(rows, schema=SCHEMA, orient="row")
