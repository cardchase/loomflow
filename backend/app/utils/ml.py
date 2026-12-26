"""Helpers shared by the modelling tools."""
from typing import Any, Dict, List

import numpy as np
import polars as pl

from app.tools.base import ConfigurationError
from app.utils.dtypes import is_numeric


def to_features(df: pl.DataFrame, cols: List[str]) -> Any:
    """Numbers as they are, dates as their parts and everything else as categories, ready for a scikit-learn pipeline."""
    out: Dict[str, pl.Series] = {}
    for col in cols:
        s, t = df[col], df.schema[col]
        if t == pl.Boolean or is_numeric(t):
            f = s.cast(pl.Float64)
            out[col] = f.set(f.is_infinite().fill_null(False), None).fill_nan(None)
        elif t == pl.Date or isinstance(t, pl.Datetime):
            out[f"{col} (day number)"] = s.cast(pl.Date).to_physical().cast(pl.Float64)
            out[f"{col} (month)"], out[f"{col} (weekday)"] = s.dt.month().cast(pl.Float64), s.dt.weekday().cast(pl.Float64)
        else:
            out[col] = s.cast(pl.String).fill_null("(empty)")
    return pl.DataFrame([v.alias(k) for k, v in out.items()]).to_pandas()


def prepare(frame: Any, scale: bool) -> Any:
    """Fills gaps and encodes categories. It is fitted on training rows only, so nothing leaks from the test rows."""
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    numbers = [c for c in frame.columns if frame[c].dtype.kind == "f"]
    words = [c for c in frame.columns if c not in numbers]
    steps = [SimpleImputer(strategy="median", keep_empty_features=True)] + ([StandardScaler()] if scale else [])
    return ColumnTransformer([("n", make_pipeline(*steps), numbers),
                              ("c", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=2, max_categories=50, sparse_output=False), words)],
                             verbose_feature_names_out=False)


def regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> List[tuple]:
    error = actual - predicted
    spread = ((actual - actual.mean()) ** 2).sum()
    usable = actual != 0
    return [("R² (1 is perfect, 0 is no better than the average)", float(1 - (error ** 2).sum() / spread) if spread > 0 else None),
            ("Average error (MAE)", float(np.abs(error).mean())), ("Typical error (RMSE)", float(np.sqrt((error ** 2).mean()))),
            ("Average error in percent (MAPE)", float(np.abs(error[usable] / actual[usable]).mean() * 100) if usable.any() else None)]


def classification_metrics(actual: List[str], predicted: List[str]) -> List[tuple]:
    from sklearn.metrics import accuracy_score, balanced_accuracy_score, precision_recall_fscore_support
    import warnings
    precision, recall, f1, _ = precision_recall_fscore_support(actual, predicted, average="macro", zero_division=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        balanced = balanced_accuracy_score(actual, predicted)
    return [("Accuracy", float(accuracy_score(actual, predicted))), ("Balanced accuracy (every class counts the same)", float(balanced)),
            ("Precision (average over classes)", float(precision)), ("Recall (average over classes)", float(recall)), ("F1 score (average over classes)", float(f1))]


def per_class(actual: List[str], predicted: List[str]) -> List[tuple]:
    out = []
    for name in sorted(set(actual) | set(predicted)):
        hit = sum(a == p == name for a, p in zip(actual, predicted))
        said, real = predicted.count(name), actual.count(name)
        out.append((f"{name}: found {hit} of {real}, right {hit} of {said} times", hit / real if real else None))
    return out


def metrics_frame(rows: List[tuple]) -> pl.DataFrame:
    return pl.DataFrame([(n, None if v is None else round(v, 6)) for n, v in rows], schema={"Metric": pl.String, "Value": pl.Float64}, orient="row")


def check_rows(count: int, need: int) -> None:
    if count < need:
        raise ConfigurationError(f"There are {count} usable rows, but at least {need} are needed.")
