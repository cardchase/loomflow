"""
Type inference for text data, plus detection of money and percentage columns.

A column is only converted when every value in it converts, so inference never
throws data away.
"""
from typing import Dict, List, Optional, Tuple

import polars as pl

from app.utils.dtypes import number_from_text


CURRENCY_BY_SYMBOL = {"$": "currency_usd", "€": "currency_eur", "£": "currency_gbp", "¥": "currency_jpy", "₹": "currency_inr"}

# Words that mean "no value" in a column that is otherwise numeric or a date. In a
# text column they are kept, because "NA" is also a region and a country code.
NULL_WORDS = ["NA", "N/A", "#N/A", "NaN", "nan", "null", "NULL", "None", "-"]

_GROUPED = r"(?:\d{1,3}(?:,\d{2,3})*|\d+)(?:\.\d+)?"
_NUMBER_LIKE = rf"^[-+]?\(?[-+]?\s*[$€£¥₹]?\s*[-+]?{_GROUPED}\)?$"
_PERCENT = r"^[-+]?\d+(?:\.\d+)?\s*%$"
_INT = r"^[-+]?(?:0|[1-9]\d{0,17})$"
_FLOAT = r"^[-+]?(?:(?:0|[1-9]\d*)(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$"

_YMD_DATES = ["%Y-%m-%d", "%Y/%m/%d"]
_NAMED_DATES = ["%d %b %Y", "%d-%b-%Y", "%d-%b-%y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y"]
_DATETIMES = ["%Y-%m-%d %H:%M:%S%.f", "%Y-%m-%dT%H:%M:%S%.f", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M",
              "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M"]


def _all_match(values: pl.Series, pattern: str) -> bool:
    return bool(values.str.contains(pattern).all())


def _parses(values: pl.Series, dtype, fmt: str) -> bool:
    return values.str.strptime(dtype, fmt, strict=False, exact=True).null_count() == 0


def _infer_column(series: pl.Series) -> Tuple[Optional[pl.Expr], Optional[str], Optional[str]]:
    """Returns (expression, semantic type, note). A None expression means "leave as text"."""
    values = series.drop_nulls().str.strip_chars()
    values = values.filter((values != "") & ~values.is_in(NULL_WORDS))
    if values.is_empty():
        return None, None, None
    values = values.unique()

    text = pl.col(series.name).str.strip_chars()
    text = pl.when(text.is_in([*NULL_WORDS, ""])).then(None).otherwise(text)
    head = values.head(50)

    if _all_match(head, _INT) and _all_match(values, _INT):
        return text.str.strip_prefix("+").cast(pl.Int64), None, None
    if _all_match(head, _FLOAT) and _all_match(values, _FLOAT):
        return text.str.strip_prefix("+").cast(pl.Float64), None, None
    if bool(values.str.to_lowercase().is_in(["true", "false"]).all()):
        return text.str.to_lowercase() == "true", None, None
    if _all_match(head, _PERCENT) and _all_match(values, _PERCENT):
        return number_from_text(text), "percentage", None

    if _all_match(head, _NUMBER_LIKE) and _all_match(values, _NUMBER_LIKE):
        joined = "".join(values.str.extract_all(r"[$€£¥₹]").list.join("").unique().to_list())
        symbols = set(joined)
        has_separator = bool(values.str.contains(r"\d,\d").any())
        leading_zero = bool(values.str.contains(r"^0\d").any())
        # Digits alone can be an id or a zip code. Only a symbol or a thousands separator proves a number.
        if len(symbols) <= 1 and (symbols or has_separator) and not leading_zero:
            return number_from_text(text), CURRENCY_BY_SYMBOL.get(joined[:1]) if symbols else None, None
        return None, None, None

    if _all_match(head, r"^[\dA-Za-z]"):
        for fmt in _YMD_DATES + _NAMED_DATES:
            if _parses(head, pl.Date, fmt) and _parses(values, pl.Date, fmt):
                return text.str.strptime(pl.Date, fmt, strict=False), None, None
        for fmt in _DATETIMES:
            if _parses(head, pl.Datetime("us"), fmt) and _parses(values, pl.Datetime("us"), fmt):
                return text.str.strptime(pl.Datetime("us"), fmt, strict=False), None, None
        if _all_match(head, r"^\d{1,2}[/-]\d{1,2}[/-]\d{4}$"):
            sep = "/" if "/" in head[0] else "-"
            dmy, mdy = f"%d{sep}%m{sep}%Y", f"%m{sep}%d{sep}%Y"
            fits = [f for f in (dmy, mdy) if _parses(values, pl.Date, f)]
            if len(fits) == 1:
                return text.str.strptime(pl.Date, fits[0], strict=False), None, None
            if len(fits) == 2:
                return None, None, (f"Column '{series.name}' holds dates that read as both day/month and month/day. "
                                    "It was kept as text. Use a Date Time tool to pick the format.")
    return None, None, None


def infer_types(df: pl.DataFrame, ignore_cols: Optional[List[str]] = None
                ) -> Tuple[pl.DataFrame, Dict[str, str], List[str]]:
    """Convert text columns to the type all their values share. Returns (df, semantic types, notes)."""
    ignore = set(ignore_cols or [])
    exprs, meta, notes = [], {}, []
    for col, dtype in df.schema.items():
        if col in ignore or dtype != pl.String:
            continue
        expr, semantic, note = _infer_column(df[col])
        if note:
            notes.append(note)
        if expr is None:
            continue
        exprs.append(expr.alias(col))
        if semantic:
            meta[col] = semantic
    return (df.with_columns(exprs) if exprs else df), meta, notes


def profile_and_cast_df(df: pl.DataFrame, ignore_cols: Optional[List[str]] = None) -> Tuple[pl.DataFrame, Dict[str, str]]:
    """Convert only the money and percentage columns, leaving other text alone."""
    ignore = set(ignore_cols or [])
    exprs, meta = [], {}
    for col, dtype in df.schema.items():
        if col in ignore or dtype != pl.String:
            continue
        expr, semantic, _ = _infer_column(df[col])
        if semantic and expr is not None:
            exprs.append(expr.alias(col))
            meta[col] = semantic
    return (df.with_columns(exprs) if exprs else df), meta
