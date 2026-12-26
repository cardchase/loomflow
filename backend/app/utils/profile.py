"""Small column descriptions for the Insights tab."""
from typing import Any, Dict, List

import polars as pl

from app.utils.dtypes import is_numeric, is_string
from app.utils.json_safe import json_safe

MAX_COLUMNS, BINS, TOP = 100, 16, 6


def profile_columns(df: pl.DataFrame) -> List[Dict[str, Any]]:
    out = []
    for name in df.columns[:MAX_COLUMNS]:
        s = df[name]
        item: Dict[str, Any] = {"name": name, "type": str(s.dtype), "nulls": s.null_count(), "blanks": 0, "unique": None}
        filled = s.drop_nulls()
        if is_string(s.dtype):
            item["blanks"] = int((filled.cast(pl.String).str.strip_chars() == "").sum())
        try:
            item["unique"] = filled.n_unique()
        except pl.exceptions.PolarsError:
            pass  # Some nested types can't be compared.
        if is_numeric(s.dtype):
            numbers = filled.cast(pl.Float64)
            numbers = numbers.filter(numbers.is_finite())
            if numbers.len():
                item.update(min=numbers.min(), max=numbers.max(), mean=numbers.mean(), median=numbers.median(), bins=_bins(numbers))
        elif s.dtype == pl.Date or isinstance(s.dtype, pl.Datetime):
            if filled.len():
                item.update(min=json_safe(filled.min()), max=json_safe(filled.max()), bins=_bins(filled.to_physical().cast(pl.Float64)))
        elif not s.dtype.is_nested() and filled.len():
            counts = filled.cast(pl.String).value_counts(sort=True).head(TOP)
            item["top"] = [{"value": v, "count": c} for v, c in counts.rows()]
        out.append(json_safe(item))
    return out


def _bins(values: pl.Series) -> List[int]:
    low, high = values.min(), values.max()
    if low == high:
        return [values.len()]
    places = ((values - low) / (high - low) * BINS).floor().clip(0, BINS - 1).cast(pl.Int64)
    counts = dict(places.value_counts().rows())
    return [counts.get(i, 0) for i in range(BINS)]
