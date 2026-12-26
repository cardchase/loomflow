from typing import Any, Dict

import numpy as np
import polars as pl

from app.tools.base import BaseNode

LEGACY = {"first": "first_n", "last": "last_n", "random": "random_n"}


class SamplingNode(BaseNode):
    MANIFEST = {
        "id": "sampling",
        "name": "Sample Records",
        "category": "prep",
        "icon": "TestTubes",
        "description": "Keep some of the rows: the first, the last, every Nth or a random set.",
        "ui_schema": [
            {"field": "sample_type", "type": "select", "label": "Which Rows", "default": "first_n",
             "options": [{"label": "First N rows", "value": "first_n"}, {"label": "Last N rows", "value": "last_n"},
                         {"label": "Skip the first N rows", "value": "skip_n"}, {"label": "1 of every N rows", "value": "every_n"},
                         {"label": "Each row has a 1 in N chance", "value": "chance_n"}, {"label": "First N% of rows", "value": "first_percent"},
                         {"label": "N random rows", "value": "random_n"}]},
            {"field": "n_records", "type": "number", "label": "N =", "default": 100, "min": 0},
            {"field": "seed", "type": "number", "label": "Random Seed", "default": None, "placeholder": "Set a number to get the same rows each time",
             "show_if": {"sample_type": ["chance_n", "random_n"]}},
            {"field": "group_by", "type": "column_multi_select", "label": "Do This for Each", "default": [], "help": "Optional. Samples every group separately."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        kind = LEGACY.get(self.text("sample_type", "first_n"), self.text("sample_type", "first_n"))
        n = self.number("n_records", 100, minimum=0)
        groups = self.columns("group_by")
        self.require_columns(df, groups)
        seed = None if str(self.param("seed", "")).strip() == "" else int(self.number("seed", 0))
        rng = np.random.default_rng(seed)

        over = (lambda e: e.over(groups)) if groups else (lambda e: e)
        row, size = over(pl.int_range(pl.len())), over(pl.len()).cast(pl.Int64)
        if kind == "first_n":
            keep = row < int(n)
        elif kind == "last_n":
            keep = size - row <= int(n)
        elif kind == "skip_n":
            keep = row >= int(n)
        elif kind == "every_n":
            keep = row % max(1, int(n)) == 0
        elif kind == "first_percent":
            keep = row < (size * n / 100).round(0)
        elif kind == "chance_n":
            keep = pl.Series(rng.random(df.height) < 1 / max(1.0, n))
        elif kind == "random_n":
            # Rank a random number, so the chosen rows stay in their original order.
            draw = df.with_columns(pl.Series("__random", rng.random(df.height)))
            keep = draw.select(over(pl.col("__random").rank("ordinal")).alias("r"))["r"] <= int(n)
        else:
            raise ValueError(f"Unknown sampling method '{kind}'.")
        return df.filter(keep)
