from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class AppendFieldsNode(BaseNode):
    MANIFEST = {
        "id": "append_fields", "name": "Append Fields", "category": "join", "icon": "PanelRightClose",
        "description": "Add every column of a small table to every row of a big one, such as a grand total or a list of scenarios.",
        "inputs": [{"id": "input", "label": "Target", "short": "T"}, {"id": "source", "label": "Source", "short": "S"}],
        "ui_schema": [
            {"field": "allow_many", "type": "boolean", "label": "Allow a source with more than 16 rows", "default": False,
             "help": "The result has target rows × source rows, which grows quickly."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df, source = self.input_frame(inputs), self.input_frame(inputs, "source")
        if source.height > 16 and not self.flag("allow_many"):
            raise ConfigurationError(f"The source has {source.height:,} rows, so the result would have {df.height * source.height:,}. Turn on the option to allow this.")
        if df.height * source.height > 200_000_000:
            raise ConfigurationError(f"The result would have {df.height * source.height:,} rows, which is too many.")
        names = {c: f"{c}_source" for c in source.columns if c in df.columns}
        return df.join(source.rename(names), how="cross", maintain_order="left_right")
