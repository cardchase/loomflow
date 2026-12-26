from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode


class CountRecordsNode(BaseNode):
    MANIFEST = {
        "id": "count_records", "name": "Count Records", "category": "transform", "icon": "Tally5",
        "description": "Give the number of rows, including 0 when there are none.",
        "ui_schema": [],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        return pl.DataFrame({"Count": [self.input_frame(inputs).height]}, schema={"Count": pl.Int64})
