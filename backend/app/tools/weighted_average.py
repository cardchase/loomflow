from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import is_numeric


class WeightedAverageNode(BaseNode):
    MANIFEST = {
        "id": "weighted_average", "name": "Weighted Average", "category": "transform", "icon": "Scale",
        "description": "An average where some rows count more, such as grades by credits or prices by quantity.",
        "ui_schema": [
            {"field": "value", "type": "column_select", "label": "Value", "default": "", "required": True},
            {"field": "weight", "type": "column_select", "label": "Weight", "default": "", "required": True},
            {"field": "group_by", "type": "column_multi_select", "label": "For Each", "default": []},
            {"field": "output_column", "type": "string", "label": "Output Column", "default": "WeightedAverage"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        value, weight, groups = self.text("value"), self.text("weight"), self.columns("group_by")
        if not value or not weight:
            raise ConfigurationError("Choose a value and a weight column.")
        self.require_columns(df, [value, weight] + groups)
        for col in (value, weight):
            if not is_numeric(df.schema[col]):
                raise ConfigurationError(f"'{col}' is not a number.")
        used = pl.col(value).is_not_null() & pl.col(weight).is_not_null()
        amount, share = pl.col(value).cast(pl.Float64), pl.col(weight).cast(pl.Float64)
        total = share.filter(used).sum()
        average = ((amount * share).sum() / pl.when(total != 0).then(total)).alias(self.text("output_column") or "WeightedAverage")
        return df.group_by(groups, maintain_order=True).agg(average) if groups else df.select(average)
