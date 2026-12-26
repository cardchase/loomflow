from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils import ml
from app.utils.dtypes import is_numeric


class EvaluateNode(BaseNode):
    MANIFEST = {
        "id": "evaluate", "name": "Measure Accuracy", "category": "datascience", "icon": "Target",
        "description": "Compare a column of predictions or forecasts with what really happened.",
        "outputs": [{"id": "metrics", "label": "Accuracy", "short": "A"}, {"id": "confusion", "label": "Actual against predicted", "short": "C"}],
        "ui_schema": [
            {"field": "actual", "type": "column_select", "label": "What Happened", "default": "", "required": True},
            {"field": "predicted", "type": "column_select", "label": "What Was Predicted", "default": "", "required": True},
            {"field": "task", "type": "select", "label": "The Values Are", "default": "auto", "options": [{"label": "Decide for me", "value": "auto"}, {"label": "Numbers", "value": "regression"}, {"label": "Categories", "value": "classification"}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        df = self.input_frame(inputs)
        a, p = self.text("actual"), self.text("predicted")
        if not a or not p:
            raise ConfigurationError("Choose the actual and the predicted column.")
        self.require_columns(df, [a, p])
        pairs = df.select(pl.col(a).alias("a"), pl.col(p).alias("p")).drop_nulls()
        if pairs.height < df.height:
            self.log(f"{df.height - pairs.height:,} rows with an empty value were left out.")
        ml.check_rows(pairs.height, 1)
        numbers = is_numeric(df.schema[a]) and is_numeric(df.schema[p])
        kind = self.text("task", "auto")
        if kind == "auto":
            kind = "regression" if numbers and pairs["a"].n_unique() > 10 else "classification"
        if kind == "regression":
            if not numbers:
                raise ConfigurationError("Both columns must be numbers.")
            pairs = pairs.cast(pl.Float64)
            table = pairs.with_columns((pl.col("a") - pl.col("p")).alias("Error")).rename({"a": "Actual", "p": "Predicted"})
            return {"metrics": ml.metrics_frame(ml.regression_metrics(pairs["a"].to_numpy(), pairs["p"].to_numpy())), "confusion": table}
        pairs = pairs.cast(pl.String)
        actual, guess = pairs["a"].to_list(), pairs["p"].to_list()
        names = sorted(set(actual) | set(guess))
        grid = pl.DataFrame({"Actual": names, **{f"Predicted {n}": [sum(x == r and y == n for x, y in zip(actual, guess)) for r in names] for n in names}})
        return {"metrics": ml.metrics_frame(ml.classification_metrics(actual, guess) + ml.per_class(actual, guess)), "confusion": grid}
