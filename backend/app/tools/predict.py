from typing import Any, Dict

import numpy as np
import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils import ml
from app.utils.dtypes import is_numeric


class PredictNode(BaseNode):
    MANIFEST = {
        "id": "predict", "name": "Predict", "category": "datascience", "icon": "BrainCircuit",
        "description": "Learn from past rows to predict a number (price, sales) or a category (will they leave?). Accuracy is measured on rows the model never saw.",
        "inputs": [{"id": "input", "label": "Rows to learn from", "short": "L"}, {"id": "score", "label": "New rows to predict", "short": "N", "optional": True}],
        "outputs": [{"id": "predictions", "label": "Predictions", "short": "P"}, {"id": "metrics", "label": "Accuracy", "short": "A"}, {"id": "importance", "label": "What matters most", "short": "I"}],
        "ui_schema": [
            {"field": "target", "type": "column_select", "label": "Column to Predict", "default": "", "required": True},
            {"field": "features", "type": "column_multi_select", "label": "Columns to Learn From", "default": [], "help": "Leave empty to use all of them. Leave out ids, and anything only known afterwards."},
            {"field": "task", "type": "select", "label": "Predict", "default": "auto", "options": [{"label": "Decide for me", "value": "auto"}, {"label": "A number", "value": "regression"}, {"label": "A category", "value": "classification"}]},
            {"field": "model", "type": "select", "label": "Model", "default": "forest",
             "options": [{"label": "Random forest (good all-rounder)", "value": "forest"}, {"label": "Gradient boosting (often most accurate)", "value": "boosting"},
                         {"label": "Linear / logistic regression (easiest to explain)", "value": "linear"}, {"label": "Decision tree", "value": "tree"}]},
            {"field": "test_size", "type": "number", "label": "Rows Kept for the Accuracy Test (%)", "default": 25, "min": 5, "max": 50},
            {"field": "seed", "type": "number", "label": "Random Seed", "default": 42, "advanced": True},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        from sklearn.inspection import permutation_importance
        from sklearn.model_selection import train_test_split
        from sklearn.pipeline import make_pipeline
        df, new = self.input_frame(inputs), inputs.get("score")
        target = self.text("target")
        if not target:
            raise ConfigurationError("Choose the column to predict.")
        features = self.columns("features") or [c for c in df.columns if c != target]
        self.require_columns(df, [target] + features)
        if target in features:
            raise ConfigurationError(f"'{target}' is the column to predict, so the model can't also learn from it.")
        if not features:
            raise ConfigurationError("Choose at least one column to learn from.")
        if new is not None:
            self.require_columns(new, features, "column in the new rows")

        known = df.filter(pl.col(target).is_not_null() & (pl.col(target).is_finite() if df.schema[target].is_float() else pl.lit(True)))
        ml.check_rows(known.height, 10)
        useless = [c for c in features if known[c].n_unique() < 2]
        ids = [c for c in features if not is_numeric(known.schema[c]) and not known.schema[c].is_temporal() and known.schema[c] != pl.Boolean
               and known.height >= 30 and known[c].n_unique() > known.height * .9]
        if useless + ids:
            self.log(f"Left out {', '.join(useless + ids)}: a column that never changes, or is different on every row, can't help.")
        features = [c for c in features if c not in useless + ids]
        if not features:
            raise ConfigurationError("None of the chosen columns can help with a prediction.")

        kind = self.text("task", "auto")
        numeric = is_numeric(df.schema[target])
        if kind == "auto":
            kind = "regression" if numeric and known[target].n_unique() > (10 if known.schema[target].is_integer() else 2) else "classification"
        if kind == "regression" and not numeric:
            raise ConfigurationError(f"'{target}' is not a number. Predict a category instead.")
        self.log(f"Predicting a {'number' if kind == 'regression' else 'category'} from {len(features)} columns and {known.height:,} rows.")

        X = ml.to_features(known, features)
        seed, share = int(self.number("seed", 42)), min(max(self.number("test_size", 25), 5), 50) / 100
        if kind == "regression":
            y: Any = known[target].cast(pl.Float64).to_numpy()
        else:
            y = np.array(known[target].cast(pl.String).to_list(), dtype=object)
            counts = known[target].cast(pl.String).value_counts()
            if counts.height < 2:
                raise ConfigurationError(f"'{target}' has only one value, so there is nothing to predict.")
            if counts.height > 100:
                raise ConfigurationError(f"'{target}' has {counts.height} different values, which is too many categories.")
        common = kind == "classification" and counts["count"].min() >= 2 and known.height * min(share, 1 - share) >= counts.height
        train_x, test_x, train_y, test_y = train_test_split(X, y, test_size=share, random_state=seed, stratify=y if common else None)
        if kind == "classification" and len(set(train_y)) < 2:
            raise ConfigurationError(f"'{target}' has too few rows of its rarest value to learn from.")

        build = lambda: make_pipeline(ml.prepare(X, self.text("model") == "linear"), self._model(kind, seed))
        model = build().fit(train_x, train_y)
        self.check_cancelled()
        guess = model.predict(test_x)
        if kind == "regression":
            plain = np.full(len(test_y), train_y.mean())
            rows = ml.regression_metrics(test_y, guess)
            rows += [("For comparison: average error if you always guess the average", float(np.abs(test_y - plain).mean()))]
            better = rows[1][1] < rows[-1][1]
        else:
            names, sizes = np.unique(train_y.astype(str), return_counts=True)
            rows = ml.classification_metrics(list(test_y), list(guess))
            rows += [("For comparison: accuracy if you always guess the most common", float(np.mean(test_y == names[sizes.argmax()])))]
            better = rows[0][1] > rows[-1][1]
            rows += ml.per_class(list(test_y), list(guess))
        rows += [("Rows learned from", float(len(train_x))), ("Rows tested on", float(len(test_x)))]
        if not better:
            self.log("Warning: the model is no better than a simple guess, so don't rely on its predictions.")
        if len(test_x) < 30:
            self.log("Warning: with so few test rows the accuracy is only a rough guide.")

        # Shuffle one column at a time in the test rows: the more the score drops, the more that column matters.
        shuffled = permutation_importance(model, test_x, test_y, n_repeats=10, random_state=seed)
        total = max(shuffled.importances_mean.clip(0).sum(), 1e-12)
        importance = pl.DataFrame({"Column": list(X.columns), "Importance": (shuffled.importances_mean.clip(0) / total).round(4).tolist(),
                                   "Score_Drop": shuffled.importances_mean.round(6).tolist()}).sort("Importance", descending=True, maintain_order=True)
        if self.text("model") == "linear":
            importance = self._with_coefficients(importance, model, kind)

        if new is not None:
            # The test told us how good it is. Now learn from every row before predicting new ones.
            final = build().fit(X, y)
            scored = self._answer(new, final, ml.to_features(new, features) if new.height else None, target, kind)
        else:
            held = known[pl.Series(test_x.index.to_numpy(), dtype=pl.UInt32)]
            scored = self._answer(held, model, test_x, target, kind)
            self.log("The predictions are for the test rows. Connect new rows to the N input to predict those.")
        return {"predictions": scored, "metrics": ml.metrics_frame(rows), "importance": importance}

    def _model(self, kind: str, seed: int) -> Any:
        from sklearn import ensemble, linear_model, tree
        number = kind == "regression"
        choice = self.text("model", "forest")
        if choice == "linear":
            return linear_model.LinearRegression() if number else linear_model.LogisticRegression(max_iter=2000)
        if choice == "tree":
            return (tree.DecisionTreeRegressor if number else tree.DecisionTreeClassifier)(max_depth=6, min_samples_leaf=3, random_state=seed)
        if choice == "boosting":
            return (ensemble.HistGradientBoostingRegressor if number else ensemble.HistGradientBoostingClassifier)(random_state=seed)
        return (ensemble.RandomForestRegressor if number else ensemble.RandomForestClassifier)(n_estimators=300, min_samples_leaf=2, n_jobs=-1, random_state=seed)

    @staticmethod
    def _with_coefficients(importance: pl.DataFrame, model: Any, kind: str) -> pl.DataFrame:
        coef = np.atleast_2d(model[-1].coef_)
        if coef.shape[0] > 1:
            return importance
        names = list(model[0].get_feature_names_out())
        scaler = dict(model[0].named_transformers_).get("n")
        values = dict(zip(names, coef[0]))
        if scaler is not None and hasattr(scaler, "steps"):
            for name, spread in zip(scaler.get_feature_names_out(), scaler[-1].scale_):
                values[name] = values[name] / spread
        return importance.with_columns(pl.Series("Effect_Per_Unit", [round(float(values[c]), 6) if c in values else None for c in importance["Column"]], dtype=pl.Float64))

    @staticmethod
    def _answer(df: pl.DataFrame, model: Any, X: Any, target: str, kind: str) -> pl.DataFrame:
        name = f"Predicted_{target}"
        if X is None:
            return df.with_columns(pl.lit(None, dtype=pl.Float64 if kind == "regression" else pl.String).alias(name))
        guess = model.predict(X)
        if kind == "regression":
            return df.with_columns(pl.Series(name, guess.astype(float)))
        return df.with_columns(pl.Series(name, [str(g) for g in guess]), pl.Series("Confidence", model.predict_proba(X).max(axis=1).round(4)))
