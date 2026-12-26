from typing import Any, Dict, List

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, common_type


def unpivot(node: BaseNode, df: pl.DataFrame, keys: List[str], values: List[str], variable: str, value: str) -> pl.DataFrame:
    """Rows come out in their original order, one after another, the way Alteryx lists them."""
    node.require_columns(df, keys + values)
    values = [c for c in (values or df.columns) if c not in keys]
    if not values:
        raise ConfigurationError("There are no columns left to turn into rows.")
    if variable == value or variable in keys or value in keys:
        raise ConfigurationError("The new column names must be different from each other and from the key columns.")
    target = common_type([df.schema[c] for c in values])
    work = df.select([pl.col(c) for c in keys] + [cast_expr(pl.col(c), df.schema[c], target).alias(c) for c in values])
    work = work.with_row_index("__row")
    order = {c: i for i, c in enumerate(values)}
    result = work.unpivot(index=["__row", *keys], on=values, variable_name=variable, value_name=value)
    return (result.with_columns(pl.col(variable).cast(pl.String))
            .sort(["__row", pl.col(variable).replace_strict(order, return_dtype=pl.Int64)], maintain_order=True).drop("__row"))


class UnpivotNode(BaseNode):
    MANIFEST = {
        "id": "unpivot",
        "name": "Unpivot",
        "category": "transform",
        "icon": "ArrowDownUp",
        "description": "Turn columns into rows (wide to long).",
        "ui_schema": [
            {"field": "id_vars", "type": "column_multi_select", "label": "Key Columns to Keep", "default": []},
            {"field": "value_vars", "type": "column_multi_select", "label": "Columns to Turn Into Rows", "default": [], "help": "Leave empty for all the others."},
            {"field": "variable_name", "type": "string", "label": "Name for the Header Column", "default": "name"},
            {"field": "value_name", "type": "string", "label": "Name for the Value Column", "default": "value"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        return unpivot(self, self.input_frame(inputs), self.columns("id_vars"), self.columns("value_vars"),
                       self.text("variable_name") or "name", self.text("value_name") or "value")
