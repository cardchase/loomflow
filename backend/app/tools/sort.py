from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode


class SortNode(BaseNode):
    MANIFEST = {
        "id": "sort",
        "name": "Sort",
        "category": "prep",
        "icon": "ArrowUpDown",
        "description": "Order rows by one or more columns.",
        "ui_schema": [],
        "defaultParams": {"rules": []},
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        rules = self.param("rules", []) or []
        if not rules and self.text("column"):
            rules = [{"column": self.text("column"), "order": "desc" if self.flag("descending") else "asc"}]
        rules = [r for r in rules if r.get("column")]
        if not rules:
            self.log("No sort column is chosen, so the order is unchanged.")
            return df
        self.require_columns(df, [r["column"] for r in rules], "sort column")
        return df.sort([r["column"] for r in rules], descending=[r.get("order") == "desc" for r in rules],
                       nulls_last=True, maintain_order=True)
