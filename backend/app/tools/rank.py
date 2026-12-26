from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class RankNode(BaseNode):
    MANIFEST = {
        "id": "rank", "name": "Rank", "category": "prep", "icon": "Medal",
        "description": "Rank rows from 1, overall or inside each group.",
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "Rank By", "default": "", "required": True},
            {"field": "order", "type": "select", "label": "Rank 1 Goes To", "default": "desc", "options": [{"label": "The largest", "value": "desc"}, {"label": "The smallest", "value": "asc"}]},
            {"field": "ties", "type": "select", "label": "If Values Are Equal", "default": "min",
             "options": [{"label": "Share a rank, then skip (1, 2, 2, 4)", "value": "min"}, {"label": "Share a rank, no gaps (1, 2, 2, 3)", "value": "dense"},
                         {"label": "Use the row order (1, 2, 3, 4)", "value": "ordinal"}, {"label": "Average (1, 2.5, 2.5, 4)", "value": "average"}]},
            {"field": "group_by", "type": "column_multi_select", "label": "Rank Inside Each", "default": []},
            {"field": "output_column", "type": "string", "label": "Output Column", "default": "Rank"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column, groups, ties = self.text("column"), self.columns("group_by"), self.text("ties", "min")
        if not column:
            raise ConfigurationError("Choose the column to rank by.")
        self.require_columns(df, [column] + groups)
        rank = pl.col(column).rank(ties, descending=self.text("order", "desc") == "desc")
        rank = rank.over(groups) if groups else rank
        return df.with_columns((rank if ties == "average" else rank.cast(pl.Int64)).alias(self.text("output_column") or "Rank"))
