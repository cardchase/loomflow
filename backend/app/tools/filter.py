import re
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import is_string
from app.utils.expressions import Compiler, ExpressionError, Value, compile_condition, lit

NO_VALUE = {"is_null", "is_not_null", "is_empty", "is_not_empty", "is_blank", "is_not_blank"}
COMPARISONS = {"==", "!=", ">", "<", ">=", "<="}


class FilterNode(BaseNode):
    MANIFEST = {
        "id": "filter",
        "name": "Filter",
        "category": "prep",
        "icon": "Filter",
        "description": "Split rows in two: T gets the rows that match, F gets the rest.",
        "outputs": [{"id": "true", "label": "True", "short": "T"}, {"id": "false", "label": "False", "short": "F"}],
        "ui_schema": [],
        "defaultParams": {"filterType": "basic", "conditions": [], "customExpression": ""},
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        df = self.input_frame(inputs)
        if self.text("filterType", "basic") == "custom":
            source = self.text("customExpression")
            if not source:
                self.log("There is no expression yet, so every row goes to T.")
                return {"true": df, "false": df.clear()}
            return self._split(df, self._custom(source, df))

        conditions = self.param("conditions", []) or []
        if not conditions and self.text("column"):
            conditions = [{"column": self.text("column"), "operator": self.text("operator", "=="), "value": self.param("value", "")}]
        # Conditions combine from top to bottom: A OR B AND C means (A OR B) AND C.
        expr = None
        for condition in conditions:
            if not condition.get("column"):
                continue
            test = self._condition(df, condition)
            if test is None:
                continue
            if expr is None:
                expr = test
            elif str(condition.get("logic", "AND")).upper() == "OR":
                expr = expr.fill_null(False) | test.fill_null(False)
            else:
                expr = expr.fill_null(False) & test.fill_null(False)
        if expr is None:
            self.log("There are no conditions yet, so every row goes to T.")
            return {"true": df, "false": df.clear()}
        return self._split(df, expr)

    def _split(self, df: pl.DataFrame, expr: pl.Expr) -> Dict[str, pl.DataFrame]:
        mask = df.select(expr.fill_null(False).alias("m"))["m"] if df.height else pl.Series("m", [], dtype=pl.Boolean)
        if len(mask) == 1 and df.height != 1:
            mask = pl.Series("m", [mask[0]] * df.height)
        result = {"true": df.filter(mask), "false": df.filter(~mask)}
        self.log(f"T: {result['true'].height:,} rows. F: {result['false'].height:,} rows.")
        return result

    def _custom(self, source: str, df: pl.DataFrame) -> pl.Expr:
        try:
            return compile_condition(source, df)
        except ExpressionError as exc:
            # Custom filters used to be SQL, so one written that way still runs.
            try:
                sql = re.sub(r"\[([^\]]+)\]", r'"\1"', source)
                expr = pl.sql_expr(sql)
                if df.head(0).select(expr.alias("x")).schema["x"] == pl.Boolean:
                    self.log("Read as an SQL condition.")
                    return expr
            except Exception:
                pass
            raise ExpressionError(f"The filter expression has a problem. {exc}")

    def _condition(self, df: pl.DataFrame, condition: Dict[str, Any]) -> Any:
        column, operator = condition["column"], condition.get("operator") or "=="
        raw = condition.get("value")
        self.require_columns(df, [column])
        dtype, col = df.schema[column], pl.col(column)
        text = col.cast(pl.String, strict=False)
        if operator in NO_VALUE:
            blank = text.str.strip_chars() == ""
            return {"is_null": col.is_null(), "is_not_null": col.is_not_null(),
                    "is_empty": text == "", "is_not_empty": col.is_not_null() & (text != ""),
                    "is_blank": col.is_null() | blank, "is_not_blank": col.is_not_null() & ~blank}[operator]
        if raw is None or str(raw) == "":
            self.log(f"The condition on '{column}' has no value yet, so it was left out.")
            return None

        value = str(raw)
        if operator in COMPARISONS:
            compiler = Compiler("TRUE", df)
            try:
                if dtype == pl.Boolean and value.strip().lower() not in ("true", "false", "yes", "no", "1", "0", "t", "f", "y", "n"):
                    raise ExpressionError(f"'{value}' is not true or false.")
                return compiler.compare(Value(col, dtype), operator, lit(value if is_string(dtype) else value.strip())).expr
            except ExpressionError as exc:
                raise ConfigurationError(f"Condition on '{column}': {exc}")
        if operator in ("in", "not_in"):
            compiler = Compiler("TRUE", df)
            options = [v.strip() for v in value.split(",") if v.strip()]
            tests = [compiler.compare(Value(col, dtype), "=", lit(v)).expr for v in options]
            found = pl.any_horizontal(tests)
            return found if operator == "in" else ~found
        tests = {
            "contains": lambda: text.str.contains(value, literal=True),
            "not_contains": lambda: ~text.str.contains(value, literal=True).fill_null(False),
            "starts_with": lambda: text.str.starts_with(value),
            "ends_with": lambda: text.str.ends_with(value),
        }
        if operator not in tests:
            raise ConfigurationError(f"Unknown filter operator '{operator}'.")
        return tests[operator]()
