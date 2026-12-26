from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.expressions import ExpressionError, compile_condition

EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$"
CHECKS = [("not_empty", "is not empty"), ("unique", "has no repeats"), ("number", "is a number"), ("date", "is a date"), ("email", "looks like an email address"),
          ("at_least", "is at least"), ("at_most", "is at most"), ("one_of", "is one of (commas)"), ("pattern", "matches the regex"), ("max_length", "has at most this many characters"),
          ("expression", "makes this expression true")]


class ValidateDataNode(BaseNode):
    MANIFEST = {
        "id": "validate_data", "name": "Validate Data", "category": "quality", "icon": "ShieldCheck",
        "description": "Check rows against your rules. Good rows go to P, bad rows go to F with the reason, and S counts the problems.",
        "outputs": [{"id": "pass", "label": "Passed", "short": "P"}, {"id": "fail", "label": "Failed", "short": "F"}, {"id": "summary", "label": "Summary", "short": "S"}],
        "ui_schema": [
            {"field": "rules", "type": "rule_list", "label": "Rules", "default": [], "checks": [{"value": v, "label": n} for v, n in CHECKS]},
            {"field": "stop", "type": "boolean", "label": "Stop the workflow if a row fails", "default": False, "help": "Use this to keep bad data out of a database or report."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        df = self.input_frame(inputs)
        rules = [r for r in (self.param("rules", []) or []) if r.get("check") and (r.get("column") or r["check"] == "expression")]
        if not rules:
            raise ConfigurationError("Add at least one rule.")
        names, tests = [], []
        for rule in rules:
            column, check, value = rule.get("column") or "", rule["check"], str(rule.get("value") if rule.get("value") is not None else "").strip()
            if check != "expression":
                self.require_columns(df, [column])
            names.append(f"{column} {dict(CHECKS).get(check, check)} {value}".replace("(commas)", "").strip().replace("  ", " ") if check != "expression" else value)
            tests.append(self._test(df, column, check, value).fill_null(False).alias(f"r{len(tests)}"))
        ok = df.select(tests)
        good = ok.select(pl.all_horizontal(pl.all()).alias("g"))["g"]
        reasons = ok.select(pl.concat_str([pl.when(~pl.col(f"r{i}")).then(pl.lit(n)) for i, n in enumerate(names)], separator="; ", ignore_nulls=True).alias("x"))["x"]
        failures = [int((~ok[f"r{i}"]).sum()) for i in range(len(names))]
        summary = pl.DataFrame({"Rule": names, "Rows_Checked": [df.height] * len(names), "Failed": failures,
                                "Pass_Rate": [round((df.height - f) / df.height * 100, 2) if df.height else 100.0 for f in failures]},
                               schema={"Rule": pl.String, "Rows_Checked": pl.Int64, "Failed": pl.Int64, "Pass_Rate": pl.Float64})
        bad = int((~good).sum())
        self.log(f"{df.height - bad:,} rows passed and {bad:,} failed.")
        if bad and self.flag("stop"):
            worst = [f"{n} ({f:,} rows)" for n, f in zip(names, failures) if f]
            raise RuntimeError(f"{bad:,} rows failed the checks: {'; '.join(worst[:5])}")
        return {"pass": df.filter(good), "fail": df.with_columns(reasons.alias("Failed_Rules")).filter(~good), "summary": summary}

    def _test(self, df: pl.DataFrame, column: str, check: str, value: str) -> pl.Expr:
        from app.utils.expressions import Compiler, Value, lit
        from app.utils.dtypes import cast_expr, is_numeric
        if check == "expression":
            try:
                return compile_condition(value, df)
            except ExpressionError as exc:
                raise ExpressionError(f"The rule '{value}' has a problem. {exc}")
        col, dtype = pl.col(column), df.schema[column]
        text = col.cast(pl.String).str.strip_chars()
        filled = col.is_not_null() & (text != "")
        # Only "is not empty" fails on an empty cell. The other rules check values that are there.
        optional = lambda test: ~filled.fill_null(False) | test.fill_null(False)
        if check == "not_empty":
            return filled
        if check == "unique":
            return optional(col.is_unique())
        if check == "number":
            return pl.lit(True) if is_numeric(dtype) else optional(cast_expr(text, pl.String, pl.Float64).is_not_null())
        if check == "date":
            return pl.lit(True) if dtype.is_temporal() else optional(cast_expr(text, pl.String, pl.Date).is_not_null())
        if check == "email":
            return optional(text.str.contains(EMAIL))
        if not value:
            raise ConfigurationError(f"The rule for '{column}' needs a value.")
        try:
            if check in ("at_least", "at_most"):
                return optional(Compiler("TRUE", df).compare(Value(col, dtype), ">=" if check == "at_least" else "<=",
                                                            lit(float(value)) if not dtype.is_temporal() else lit(value)).expr)
            if check == "one_of":
                return optional(text.is_in([v.strip() for v in value.split(",")]))
            if check == "max_length":
                return optional(text.str.len_chars() <= int(value))
            if check == "pattern":
                pl.Series(["x"]).str.contains(value)
                return optional(text.str.contains(value))
        except (ValueError, pl.exceptions.ComputeError) as exc:
            raise ConfigurationError(f"The rule for '{column}' has a value that can't be used: '{value}'. {str(exc).splitlines()[0]}")
        raise ConfigurationError(f"Unknown check '{check}'.")
