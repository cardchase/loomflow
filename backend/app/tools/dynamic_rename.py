import re
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class DynamicRenameNode(BaseNode):
    MANIFEST = {
        "id": "dynamic_rename", "name": "Dynamic Rename", "category": "prep", "icon": "PencilLine",
        "description": "Rename many columns at once: tidy them, use the first row as names, add a prefix or replace text.",
        "ui_schema": [
            {"field": "mode", "type": "select", "label": "How", "default": "clean",
             "options": [{"label": "Tidy names (Total Sales ($) to total_sales)", "value": "clean"}, {"label": "Take names from the first row", "value": "first_row"},
                         {"label": "Add before the name", "value": "prefix"}, {"label": "Add after the name", "value": "suffix"},
                         {"label": "Replace text in names", "value": "replace"}, {"label": "Change to upper case", "value": "upper"}, {"label": "Change to lower case", "value": "lower"}]},
            {"field": "columns", "type": "column_multi_select", "label": "Columns", "default": [], "help": "Leave empty for all of them."},
            {"field": "text", "type": "string", "label": "Text to Add", "default": "", "show_if": {"mode": ["prefix", "suffix"]}},
            {"field": "find", "type": "string", "label": "Find", "default": "", "show_if": {"mode": ["replace"]}},
            {"field": "replace", "type": "string", "label": "Replace With", "default": "", "show_if": {"mode": ["replace"]}},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols, mode = self.columns("columns") or df.columns, self.text("mode", "clean")
        self.require_columns(df, cols)
        if mode == "first_row":
            if not df.height:
                raise ConfigurationError("There is no first row to take names from.")
            first = df.row(0, named=True)
            change = lambda c: str(first[c]).strip() if first[c] is not None and str(first[c]).strip() else c
        else:
            add = str(self.param("text", ""))
            change = {"clean": lambda c: re.sub(r"\W+", "_", c, flags=re.UNICODE).strip("_").lower() or "column",
                      "prefix": lambda c: add + c, "suffix": lambda c: c + add, "upper": str.upper, "lower": str.lower,
                      "replace": lambda c: c.replace(str(self.param("find", "")), str(self.param("replace", ""))) if self.param("find") else c}.get(mode)
            if change is None:
                raise ConfigurationError(f"Unknown mode '{mode}'.")
        names, used = {}, {c for c in df.columns if c not in cols}
        for col in cols:
            base, new, n = change(col) or col, None, 1
            while new is None or new in used:
                new, n = base if n == 1 else f"{base}_{n}", n + 1
            used.add(new)
            names[col] = new
        out = df.rename(names)
        return out.slice(1) if mode == "first_row" else out
