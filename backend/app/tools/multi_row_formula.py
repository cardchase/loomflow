from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, parse_type
from app.utils.expressions import ExpressionError, compile_expression


class MultiRowFormulaNode(BaseNode):
    MANIFEST = {
        "id": "multi_row_formula", "name": "Multi-Row Formula", "category": "prep", "icon": "Rows3",
        "description": "Use values from the rows above or below, such as the change since last month: [Sales] - [Row-1:Sales].",
        "ui_schema": [
            {"field": "output_column", "type": "string", "label": "Output Column", "default": "NewColumn"},
            {"field": "expression", "type": "expression", "label": "Expression", "default": "", "placeholder": "[Sales] - [Row-1:Sales]",
             "help": "[Row-1:Column] is the row above and [Row+1:Column] the row below."},
            {"field": "data_type", "type": "select", "label": "Type", "options": ["Auto", "String", "Int64", "Float64", "Boolean", "Date", "Datetime"], "default": "Auto"},
            {"field": "group_by", "type": "column_multi_select", "label": "Start Again for Each", "default": []},
            {"field": "outside", "type": "select", "label": "Before the First and After the Last Row, Use", "default": "null",
             "options": [{"label": "Nothing (null)", "value": "null"}, {"label": "0 or blank text", "value": "zero"}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        name, source = self.text("output_column"), self.text("expression")
        if not name or not source:
            raise ConfigurationError("Enter a column name and an expression.")
        groups = self.columns("group_by")
        self.require_columns(df, groups)
        if name.lower() in [c.lower() for c in df.columns] and f"row-1:{name}".lower() in source.lower().replace(" ", ""):
            self.log("The formula reads the old values of the column it replaces, not the new ones. For running totals use the Running Total tool.")
        try:
            value = compile_expression(source, df, allow_rows=True, row_groups=groups, row_fill="zero" if self.text("outside") == "zero" else None)
        except ExpressionError as exc:
            raise ExpressionError(f"The expression has a problem. {exc}")
        type_name = self.text("data_type", "Auto")
        return df.with_columns(cast_expr(value.expr, value.dtype, parse_type(type_name), type_name).alias(name))
