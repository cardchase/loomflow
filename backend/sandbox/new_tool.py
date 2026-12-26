from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode


class SandboxNode(BaseNode):
    """A starting point for your own tool. Change it, press refresh in the sandbox and try it."""

    MANIFEST = {
        "id": "SandboxTool",
        "name": "Sandbox Tool",
        "description": "Adds a greeting to every row.",
        "category": "Development",
        "icon": "Settings",
        "ui_schema": [
            {"field": "sandbox_param", "label": "Greeting", "type": "string", "default": "Hello"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        self.log("This line shows up in the tool's log.")
        return df.with_columns(pl.lit(self.text("sandbox_param")).alias("Greeting"))
