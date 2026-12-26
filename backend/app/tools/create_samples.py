from typing import Any, Dict

import numpy as np
import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class CreateSamplesNode(BaseNode):
    MANIFEST = {
        "id": "create_samples", "name": "Split Train / Test", "category": "datascience", "icon": "Split",
        "description": "Divide rows at random: E to build a model, V to check it and H to hold back.",
        "outputs": [{"id": "estimation", "label": "Train", "short": "E"}, {"id": "validation", "label": "Test", "short": "V"}, {"id": "holdout", "label": "Holdout", "short": "H"}],
        "ui_schema": [
            {"field": "train", "type": "number", "label": "Train %", "default": 80, "min": 0, "max": 100},
            {"field": "test", "type": "number", "label": "Test %", "default": 20, "min": 0, "max": 100, "help": "Anything left over goes to H."},
            {"field": "stratify", "type": "column_select", "label": "Keep the Same Mix Of", "default": "", "help": "Optional. For example, the same share of Yes and No in each part."},
            {"field": "seed", "type": "number", "label": "Random Seed", "default": 42, "help": "The same seed gives the same split."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        df = self.input_frame(inputs)
        train, test, group = self.number("train", 80, minimum=0), self.number("test", 20, minimum=0), self.text("stratify")
        if train + test > 100:
            raise ConfigurationError(f"Train and test add up to {train + test:g}%. They can't be more than 100%.")
        if group:
            self.require_columns(df, [group])
        draw = pl.DataFrame({"g": df[group].cast(pl.String) if group else pl.Series([""] * df.height, dtype=pl.String),
                             "r": np.random.default_rng(int(self.number("seed", 42))).random(df.height)})
        # Each row's place in a shuffled queue of its group, from 0 to 100.
        part = draw.select(((pl.col("r").rank("ordinal") - 0.5) / pl.len() * 100).over("g").alias("p"))["p"]
        return {"estimation": df.filter(part <= train), "validation": df.filter((part > train) & (part <= train + test)), "holdout": df.filter(part > train + test)}
