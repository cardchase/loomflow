from typing import Any, Callable, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, exact, is_numeric

NUMERIC_ONLY = {"sum", "mean", "median", "std", "var"}


def _join_text(e: pl.Expr) -> pl.Expr:
    return e.cast(pl.String).drop_nulls().str.join(", ")


ACTIONS: Dict[str, Callable[[pl.Expr], pl.Expr]] = {
    "sum": lambda e: e.sum(), "count": lambda e: e.count(), "count_all": lambda e: e.len(),
    "count_unique": lambda e: e.drop_nulls().n_unique(), "count_null": lambda e: e.null_count(),
    "min": lambda e: e.min(), "max": lambda e: e.max(), "mean": lambda e: e.mean(), "median": lambda e: e.median(),
    "std": lambda e: e.std(), "var": lambda e: e.var(),
    "first": lambda e: e.first(ignore_nulls=False), "last": lambda e: e.last(ignore_nulls=False),
    "mode": lambda e: e.drop_nulls().mode(maintain_order=True).first(),
    "concat": _join_text, "concat_unique": lambda e: _join_text(e.unique(maintain_order=True)),
}


class SummarizeNode(BaseNode):
    MANIFEST = {
        "id": "summarize",
        "name": "Summarize",
        "category": "transform",
        "icon": "Sigma",
        "description": "Group rows and work out totals, counts, averages and more for each group.",
        "ui_schema": [{"field": "actions", "type": "summarize_actions", "label": "Summarize Rules", "default": []}],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        actions = [a for a in (self.param("actions", []) or []) if a.get("column")]
        if not actions:
            actions = [{"column": g, "action": "group_by"} for g in self.columns("group_by")]
            if self.text("agg_column"):
                actions.append({"column": self.text("agg_column"), "action": self.text("agg_function", "sum"),
                                "output": self.text("output_name", "Aggregated")})
        if not actions:
            self.log("No rules yet, so the data passes through unchanged.")
            return df
        self.require_columns(df, [a["column"] for a in actions])

        groups: Dict[str, str] = {}
        aggs, names, semantic = [], [], {}
        for rule in actions:
            col, action = rule["column"], str(rule.get("action") or "group_by").lower()
            if action == "group_by":
                groups.setdefault(col, rule.get("output") or col)
                continue
            if action not in ACTIONS:
                raise ConfigurationError(f"Unknown summary '{action}'.")
            out = rule.get("output") or f"{action}_{col}"
            dtype, expr = df.schema[col], pl.col(col)
            if action in NUMERIC_ONLY and not is_numeric(dtype) and dtype != pl.Boolean:
                if dtype != pl.String:
                    raise ConfigurationError(f"'{col}' is {dtype}, so its {action} can't be worked out.")
                converted = df.select(cast_expr(expr, dtype, pl.Float64).alias("x"))["x"]
                if converted.null_count() > df[col].null_count() + int((df[col].str.strip_chars() == "").sum() or 0):
                    raise ConfigurationError(f"'{col}' holds text, so its {action} can't be worked out. Convert it to a number first.")
                expr = cast_expr(expr, dtype, pl.Float64)
            aggs.append((exact(expr, dtype, ACTIONS["sum"]) if action == "sum" else ACTIONS[action](expr)).alias(out))
            names.append(out)
            if col in self.upstream_semantic_metadata and action in ("sum", "min", "max", "mean", "median", "first", "last", "mode"):
                semantic[out] = self.upstream_semantic_metadata[col]
        out_names = list(groups.values()) + names
        repeated = {n for n in out_names if out_names.count(n) > 1}
        if repeated:
            raise ConfigurationError(f"More than one result is called {', '.join(sorted(repeated))}. Give each its own name.")

        if not groups:
            result = df.select(aggs)
        elif not aggs:
            result = df.select(list(groups)).unique(maintain_order=True).rename(groups)
        else:
            keys = [pl.col(c).alias(n) for c, n in groups.items()]
            result = df.group_by(keys, maintain_order=True).agg(aggs)
        self._semantic_metadata = semantic
        return result
