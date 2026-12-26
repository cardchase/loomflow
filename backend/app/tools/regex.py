import re
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, parse_type


class RegexNode(BaseNode):
    MANIFEST = {
        "id": "regex",
        "name": "Regex",
        "category": "parse",
        "icon": "Brackets",
        "description": "Find, extract or replace text by pattern.",
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "Column", "default": "", "required": True},
            {"field": "mode", "type": "select", "label": "What to Do", "default": "extract",
             "options": [{"label": "Extract groups into columns", "value": "extract"}, {"label": "Replace matches", "value": "replace"},
                         {"label": "Flag rows that match", "value": "match"}, {"label": "Split matches into rows", "value": "rows"}]},
            {"field": "pattern", "type": "string", "label": "Pattern", "default": "", "placeholder": r"e.g. (\d{3})-(\d{4})", "monospace": True},
            {"field": "ignore_case", "type": "boolean", "label": "Ignore upper and lower case", "default": False},
            {"field": "outputColumns", "type": "dynamic_output_columns", "label": "Output Columns", "default": [], "show_if": {"mode": ["extract"]}},
            {"field": "replacement", "type": "string", "label": "Replace With", "default": "", "show_if": {"mode": ["replace"]}, "help": "Use ${1} for the first group."},
            {"field": "output_column", "type": "string", "label": "Output Column", "default": "", "show_if": {"mode": ["replace", "match", "rows"]},
             "placeholder": "Leave empty for the default name"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column, pattern = self.text("column"), str(self.param("pattern", ""))
        if not column or not pattern:
            raise ConfigurationError("Choose a column and enter a pattern.")
        self.require_columns(df, [column])
        if self.flag("ignore_case"):
            pattern = f"(?i){pattern}"
        try:
            pl.Series(["x"]).str.contains(pattern)
        except Exception as exc:
            hint = " Lookaheads such as (?=...) are not supported." if re.search(r"\(\?<?[=!]", pattern) else ""
            raise ConfigurationError(f"The pattern is not valid.{hint} {str(exc).splitlines()[0]}")

        text = pl.col(column).cast(pl.String)
        mode, name = self.text("mode", "extract"), self.text("output_column")
        if mode == "replace":
            return df.with_columns(text.str.replace_all(pattern, str(self.param("replacement", ""))).alias(name or column))
        if mode == "match":
            return df.with_columns(text.str.contains(pattern).fill_null(False).alias(name or f"{column}_Matched"))
        if mode == "rows":
            return df.with_columns(text.str.extract_all(pattern).alias(name or f"{column}_Match")).explode(name or f"{column}_Match")

        outputs = [o for o in (self.param("outputColumns", []) or []) if o.get("name")]
        groups = pl.Series(["x"]).str.extract_groups(pattern).struct.fields
        if not outputs:
            outputs = [{"name": f"{column}_{g}" if str(g).isdigit() else g, "type": ""} for g in groups] or [{"name": f"{column}_Match", "type": ""}]
        if groups and len(outputs) > len(groups):
            raise ConfigurationError(f"The pattern has {len(groups)} group(s) in brackets but {len(outputs)} output columns are set.")
        if not groups and len(outputs) > 1:
            raise ConfigurationError("Put brackets around each part of the pattern to extract, one per output column.")
        exprs = []
        for i, output in enumerate(outputs):
            expr = text.str.extract(pattern, i + 1 if groups else 0)
            target = parse_type(output.get("type"))
            exprs.append(cast_expr(expr, pl.String, target, output.get("type")).alias(output["name"]))
        result = df.with_columns(exprs)
        matched = df.select(text.str.contains(pattern).sum()).item() or 0
        self.log(f"{matched:,} of {df.height:,} rows match the pattern.")
        return result
