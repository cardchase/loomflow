from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, is_numeric, is_string


class ImputationNode(BaseNode):
    MANIFEST = {
        "id": "imputation", "name": "Fill Missing Values", "category": "prep", "icon": "PaintBucket",
        "description": "Replace empty values with the average, the median, the most common value, a neighbour or a value you choose.",
        "ui_schema": [
            {"field": "columns", "type": "column_multi_select", "label": "Columns", "default": []},
            {"field": "method", "type": "select", "label": "Replace Empty Values With", "default": "mean",
             "options": [{"label": "The average", "value": "mean"}, {"label": "The median", "value": "median"}, {"label": "The most common value", "value": "mode"},
                         {"label": "The value above", "value": "forward"}, {"label": "The value below", "value": "backward"},
                         {"label": "A straight line between neighbours", "value": "interpolate"}, {"label": "A value I choose", "value": "value"}]},
            {"field": "value", "type": "string", "label": "Value", "default": "", "show_if": {"method": ["value"]}},
            {"field": "also", "type": "string", "label": "Also Treat This as Empty", "default": "", "placeholder": "e.g. -999 or N/A"},
            {"field": "group_by", "type": "column_multi_select", "label": "Work It Out for Each", "default": [], "help": "For example, use the average of the same city."},
            {"field": "add_flag", "type": "boolean", "label": "Add a column that marks the filled rows", "default": False},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols, groups, method = self.columns("columns"), self.columns("group_by"), self.text("method", "mean")
        if not cols:
            raise ConfigurationError("Choose at least one column.")
        self.require_columns(df, cols + groups)
        also, exprs, flags = self.text("also"), [], []
        for col in cols:
            dtype, e = df.schema[col], pl.col(col)
            if also:
                marker = pl.select(cast_expr(pl.lit(also), pl.String, dtype)).item()
                if marker is not None:
                    e = pl.when(e == pl.lit(marker, dtype=dtype)).then(None).otherwise(e)
            if dtype.is_float():
                e = e.fill_nan(None)
            if is_string(dtype):
                e = pl.when(e.cast(pl.String).str.strip_chars() != "").then(e)
            if method in ("mean", "median", "interpolate") and not is_numeric(dtype):
                raise ConfigurationError(f"'{col}' is not a number. Use the most common value, a neighbour or a value you choose.")
            over = (lambda x: x.over(groups)) if groups else (lambda x: x)
            if method in ("mean", "median"):
                fill = over(getattr(e, method)())
                new = e.cast(pl.Float64).fill_null(fill)
            elif method == "mode":
                new = e.fill_null(over(e.drop_nulls().mode(maintain_order=True).first()))
            elif method in ("forward", "backward"):
                new = over(e.fill_null(strategy=method))
            elif method == "interpolate":
                new = over(e.cast(pl.Float64).interpolate())
            else:
                value = pl.select(cast_expr(pl.lit(self.text("value")), pl.String, dtype)).item()
                if value is None:
                    raise ConfigurationError(f"'{self.text('value')}' does not fit the column '{col}', which is {dtype}.")
                new = e.fill_null(pl.lit(value, dtype=dtype))
            exprs.append(new.alias(col))
            flags.append(e.is_null().alias(f"{col}_Filled"))
        marks = df.select(flags)
        out = df.with_columns(exprs)
        for col in cols:
            empty, left = int(marks[f"{col}_Filled"].sum()), out[col].null_count()
            self.log(f"{col}: filled {empty - left:,} of {empty:,} empty values.")
        if self.flag("add_flag"):
            out = out.with_columns([(pl.Series(m.name, m) & pl.col(m.name[:-7]).is_not_null()).alias(m.name) for m in marks.get_columns()])
        return out
