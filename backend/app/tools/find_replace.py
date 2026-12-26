import re
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class FindReplaceNode(BaseNode):
    MANIFEST = {
        "id": "find_replace", "name": "Find Replace", "category": "join", "icon": "Replace",
        "description": "Look values up in a second table, then replace them or add columns from it, like VLOOKUP.",
        "inputs": [{"id": "input", "label": "Data", "short": "F"}, {"id": "lookup", "label": "Lookup table", "short": "R"}],
        "ui_schema": [
            {"field": "find_column", "type": "column_select", "label": "Column to Search In", "default": "", "required": True},
            {"field": "lookup_column", "type": "column_select", "source": "lookup", "label": "Value to Find (lookup table)", "default": "", "required": True},
            {"field": "match", "type": "select", "label": "Match", "default": "exact",
             "options": [{"label": "The whole value", "value": "exact"}, {"label": "Any part of the text", "value": "any"}, {"label": "The start of the text", "value": "start"}]},
            {"field": "ignore_case", "type": "boolean", "label": "Ignore upper and lower case", "default": False},
            {"field": "action", "type": "select", "label": "Then", "default": "replace",
             "options": [{"label": "Replace the text found", "value": "replace"}, {"label": "Add columns from the lookup table", "value": "append"}]},
            {"field": "replace_column", "type": "column_select", "source": "lookup", "label": "Replace With (lookup table)", "default": "", "show_if": {"action": ["replace"]}},
            {"field": "append_columns", "type": "column_multi_select", "source": "lookup", "label": "Columns to Add (lookup table)", "default": [], "show_if": {"action": ["append"]}},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df, table = self.input_frame(inputs), self.input_frame(inputs, "lookup")
        column, key, action = self.text("find_column"), self.text("lookup_column"), self.text("action", "replace")
        new = [self.text("replace_column")] if action == "replace" else self.columns("append_columns")
        if not column or not key or not any(new):
            raise ConfigurationError("Choose the column to search, the lookup column and what to bring back.")
        self.require_columns(df, [column])
        self.require_columns(table, [key] + new, "lookup column")
        table = table.drop_nulls(key).filter(pl.col(key).cast(pl.String) != "")
        if table[key].n_unique() < table.height:
            self.log("Some lookup values appear more than once. The first one is used.")
            table = table.unique(key, keep="first", maintain_order=True)
        text = lambda e: e.cast(pl.String).str.to_lowercase() if self.flag("ignore_case") else e.cast(pl.String)
        match = self.text("match", "exact")
        terms = text(table[key]).to_list()

        if match == "exact":
            hit = text(df[column])
        else:
            # Longest first, so "New York City" wins over "New York".
            pattern = "|".join(re.escape(t) for t in sorted(set(terms), key=len, reverse=True))
            if not pattern:
                return df
            finder = re.compile(f"^(?:{pattern})" if match == "start" else pattern)
            if action == "replace":
                swap = dict(zip(terms, table[new[0]].cast(pl.String).fill_null("").to_list()))
                finder = re.compile(finder.pattern, re.I if self.flag("ignore_case") else 0)
                fold = (lambda s: s.lower()) if self.flag("ignore_case") else (lambda s: s)
                done = [None if v is None else finder.sub(lambda m: swap.get(fold(m.group(0)), m.group(0)), v) for v in df[column].cast(pl.String).to_list()]
                return df.with_columns(pl.Series(column, done, dtype=pl.String))
            hit = pl.Series([None if v is None else (m.group(0) if (m := finder.search(v)) else None) for v in text(df[column]).to_list()], dtype=pl.String)

        look = table.select([text(pl.col(key)).alias("__k")] + [pl.col(c).alias(f"__n{i}") for i, c in enumerate(new)]).unique("__k", keep="first", maintain_order=True)
        joined = df.with_columns(hit.alias("__k")).join(look, on="__k", how="left", maintain_order="left")
        found = joined.select(pl.col("__k").is_in(look["__k"].implode()).fill_null(False).sum()).item()
        self.log(f"{found:,} of {df.height:,} rows were found in the lookup table.")
        if action == "replace":
            same = table.schema[new[0]] == df.schema[column]
            fresh, old = pl.col("__n0"), pl.col(column)
            swapped = pl.when(pl.col("__k").is_in(look["__k"].implode()).fill_null(False)).then(fresh if same else fresh.cast(pl.String)).otherwise(old if same else old.cast(pl.String))
            return joined.with_columns(swapped.alias(column)).select(df.columns)
        names = {f"__n{i}": c if c not in df.columns else f"{c}_lookup" for i, c in enumerate(new)}
        return joined.drop("__k").rename(names)
