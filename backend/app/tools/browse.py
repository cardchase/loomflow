from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode


class BrowseNode(BaseNode):
    MANIFEST = {
        "id": "browse",
        "name": "Browse",
        "category": "inout",
        "icon": "Search",
        "description": "Look at the data, a chart or a report at this point in the flow.",
        "outputs": [],
        "ui_schema": [{"field": "info", "type": "display_only", "label": "Run the workflow, then select this tool to see its data below."}],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        return self.input_frame(inputs)
