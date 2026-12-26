from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, parse_type
from app.utils.expressions import ExpressionError, Value, compile_expression, lit


class MultiFieldFormulaNode(BaseNode):
    MANIFEST = {
        "id": "multi_field_formula", "name": "Multi-Field Formula", "category": "prep", "icon": "Columns3",
        "description": "Apply one expression to many columns at once.",
        "ui_schema": [
            {"field": "columns", "type": "column_multi_select", "label": "Columns", "default": []},
            {"field": "expression", "type": "expression", "label": "Expression", "default": "", "placeholder": "Round([_CurrentField_], 2)",
             "help": "[_CurrentField_] is the value and [_CurrentFieldName_] the name of each column."},
            {"field": "data_type", "type": "select", "label": "Type", "options": ["Auto", "String", "Int64", "Float64", "Boolean", "Date", "Datetime"], "default": "Auto"},
            {"field": "copy", "type": "boolean", "label": "Keep the originals and add new columns", "default": False},
            {"field": "prefix", "type": "string", "label": "Prefix for New Columns", "default": "New_", "show_if": {"copy": [True]}},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols, source = self.columns("columns"), self.text("expression")
        if not cols or not source:
            raise ConfigurationError("Choose columns and enter an expression.")
        self.require_columns(df, cols)
        type_name = self.text("data_type", "Auto")
        prefix = (self.text("prefix") or "New_") if self.flag("copy") else ""
        exprs = []
        for col in cols:
            try:
                value = compile_expression(source, df, extra={"_CurrentField_": Value(pl.col(col), df.schema[col]), "_CurrentFieldName_": lit(col)})
            except ExpressionError as exc:
                raise ExpressionError(f"The expression has a problem for '{col}'. {exc}")
            exprs.append(cast_expr(value.expr, value.dtype, parse_type(type_name), type_name).alias(prefix + col))
        return df.with_columns(exprs)
