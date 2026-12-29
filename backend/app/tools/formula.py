from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode
from app.utils.dtypes import cast_expr, explain_overflow, parse_type
from app.utils.expressions import ExpressionError, compile_expression


class FormulaNode(BaseNode):
    MANIFEST = {
        "id": "formula",
        "name": "Formula",
        "category": "prep",
        "icon": "Calculator",
        "description": "Add or change columns with expressions. Each formula can use the ones above it.",
        "ui_schema": [
            {"field": "formulas", "type": "formula_array", "label": "Formulas",
             "default": [{"output_column": "NewColumn", "expression": "", "data_type": "Auto"}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        for item in self.param("formulas", []) or []:
            name, source = str(item.get("output_column") or "").strip(), str(item.get("expression") or "").strip()
            if not name or not source:
                continue
            try:
                value = compile_expression(source, df)
                type_name = item.get("data_type") or "Auto"
                target = parse_type(type_name)
                before = df
                df = df.with_columns(cast_expr(value.expr, value.dtype, target, type_name).alias(name))
            except ExpressionError as exc:
                raise ExpressionError(f"Formula for '{name}': {exc}")
            except Exception as exc:
                raise ExpressionError(f"Formula for '{name}' failed: {explain_overflow(str(exc)).splitlines()[0]}")
            if target is not None and value.dtype != target and before.height:
                lost = df[name].null_count() - before.select(value.expr.alias("x").null_count()).item()
                if lost > 0:
                    self.log(f"Warning: {lost:,} results for '{name}' could not be stored as {type_name} and are empty.")
            self.log(f"'{name}' = {source}")
        return df
