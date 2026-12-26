from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import align_frames
from app.utils.readers import concat_aligned


class UnionNode(BaseNode):
    MANIFEST = {
        "id": "union",
        "name": "Union",
        "category": "join",
        "icon": "Layers",
        "description": "Stack tables on top of each other. Connect as many as you like.",
        "inputs": [{"id": "input", "label": "Inputs", "multiple": True}],
        "ui_schema": [
            {"field": "how", "type": "select", "label": "Match Columns", "default": "diagonal",
             "options": [{"label": "By name", "value": "diagonal"}, {"label": "By position", "value": "vertical"}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        frames = inputs.get("input")
        if frames is None:
            raise ConfigurationError("Connect data to Union first.")
        frames = [f for f in (frames if isinstance(frames, list) else [frames]) if f.width]
        if not frames:
            return pl.DataFrame()
        if self.text("how", "diagonal") == "vertical":
            widths = {f.width for f in frames}
            if len(widths) > 1:
                raise ConfigurationError(f"Matching by position needs the same number of columns in every table, but they have {sorted(widths)}.")
            frames = [f.rename(dict(zip(f.columns, frames[0].columns))) for f in frames]
            frames, changed = align_frames(frames)
            if changed:
                self.log(f"Columns with different types were widened to match: {', '.join(changed)}")
            return pl.concat(frames, how="vertical_relaxed")
        return concat_aligned(frames, self.log)
