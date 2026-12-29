"""Type names shared by the UI and the tools, and casts that behave the way people expect."""
import re
from typing import Any, Iterable, Optional

import polars as pl

INTEGER_TYPES = (pl.Int8, pl.Int16, pl.Int32, pl.Int64, pl.Int128, pl.UInt8, pl.UInt16, pl.UInt32, pl.UInt64)
FLOAT_TYPES = (pl.Float32, pl.Float64)

DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d %b %Y", "%d-%b-%Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y",
                "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%m/%d/%Y", "%m-%d-%Y", "%Y%m%d"]
TIME_FORMATS = ["%H:%M:%S%.f", "%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p"]
# %.f also matches an empty fraction.
DATETIME_FORMATS = [f"{d}{sep}{t}" for d in DATE_FORMATS[:-1] for sep in (" ", "T")
                    for t in ("%H:%M:%S%.f", "%H:%M", "%I:%M:%S %p", "%I:%M %p")
                    if not (sep == "T" and not d.startswith("%Y-"))]

TRUE_WORDS = ["true", "t", "yes", "y", "1"]
FALSE_WORDS = ["false", "f", "no", "n", "0"]

_NUMBER_NOISE = r"[\s,$€£¥₹]"


def is_numeric(dtype: Any) -> bool:
    return dtype is not None and dtype.is_numeric()


def is_integer(dtype: Any) -> bool:
    return dtype is not None and dtype.is_integer()


def wide(expr: pl.Expr, dtype: Any) -> pl.Expr:
    """Small whole numbers, which Parquet and Arrow files often hold, wrap around when a result is too big for them."""
    small = is_integer(dtype) and dtype not in (pl.Int64, pl.Int128)
    return expr.cast(pl.Int64) if small else expr


def exact(expr: pl.Expr, dtype: Any, work: Any) -> pl.Expr:
    """Does whole-number work with room to spare. A result that does not fit is an error, never a wrong number."""
    return work(expr.cast(pl.Int128)).cast(pl.Int64) if is_integer(dtype) else work(expr)


def explain_overflow(message: str) -> str:
    if "conversion from `i128`" in message or "conversion from `u64`" in message:
        return "A result is too big for a whole number (more than 9,223,372,036,854,775,807). Change the column to a decimal number first."
    return message


def is_string(dtype: Any) -> bool:
    return dtype == pl.String or isinstance(dtype, (pl.Categorical, pl.Enum))


def is_nested(dtype: Any) -> bool:
    return dtype is not None and dtype.is_nested()


def parse_type(name: Any) -> Optional[Any]:
    """Map a type name from the UI, a saved workflow or Alteryx to a Polars type. None means "leave as is"."""
    text = str(name or "").strip().lower()
    if not text or text in ("auto", "keep", "default", "unchanged"):
        return None
    if "currency" in text or "percent" in text:
        return pl.Float64
    if "datetime" in text or "timestamp" in text:
        return pl.Datetime("us")
    if re.match(r"^date\b", text) or text == "date":
        return pl.Date
    if re.match(r"^time\b", text):
        return pl.Time
    if "bool" in text:
        return pl.Boolean
    if text in ("byte", "int16", "int32", "int64", "int", "integer") or re.match(r"^u?int\d*$", text):
        return pl.Int64 if text in ("int", "integer", "byte") or text.startswith("u") else getattr(pl, text.capitalize())
    if text in ("float32",):
        return pl.Float32
    if text in ("float", "double", "float64", "decimal", "fixeddecimal", "number", "numeric", "numerical") \
            or text.startswith("decimal"):
        return pl.Float64
    return pl.String


def try_strptime(expr: pl.Expr, dtype: Any, formats: Iterable[str]) -> pl.Expr:
    """First format that parses wins, cell by cell. Cells no format fits become null."""
    return pl.coalesce([expr.str.strptime(dtype, f, strict=False, exact=True) for f in formats])


def number_from_text(expr: pl.Expr) -> pl.Expr:
    """'$1,234.50' -> 1234.5, '(20)' -> -20, '5%' -> 0.05"""
    clean = expr.str.replace_all(_NUMBER_NOISE, "").str.replace(r"^\((.+)\)$", "-${1}").str.replace(r"^\+", "")
    return (
        pl.when(clean.str.ends_with("%"))
        .then(clean.str.strip_chars_end("%").cast(pl.Float64, strict=False) / 100)
        .otherwise(clean.cast(pl.Float64, strict=False))
    )


def cast_expr(expr: pl.Expr, source: Any, target: Any, type_name: str = "") -> pl.Expr:
    """
    Cast without raising: values that cannot be converted become null.
    `type_name` keeps the UI's Currency and Percentage intent, which both map to Float64.
    """
    if target is None or source == target:
        return expr
    name = str(type_name).lower()

    if target == pl.String:
        if is_nested(source):
            return expr.map_elements(_to_json_text, return_dtype=pl.String)
        if isinstance(source, pl.Datetime):
            return expr.dt.to_string("%Y-%m-%d %H:%M:%S")
        return expr.cast(pl.String, strict=False)

    if is_string(source):
        text = expr.cast(pl.String).str.strip_chars()
        if target == pl.Boolean:
            low = text.str.to_lowercase()
            return pl.when(low.is_in(TRUE_WORDS)).then(True).when(low.is_in(FALSE_WORDS)).then(False).otherwise(None)
        if target == pl.Date:
            return pl.coalesce([try_strptime(text, pl.Date, DATE_FORMATS),
                                try_strptime(text, pl.Datetime("us"), DATETIME_FORMATS).dt.date()])
        if isinstance(target, pl.Datetime) or target == pl.Datetime:
            return pl.coalesce([try_strptime(text, pl.Datetime("us"), DATETIME_FORMATS),
                                try_strptime(text, pl.Date, DATE_FORMATS).cast(pl.Datetime("us"))])
        if target == pl.Time:
            return try_strptime(text, pl.Time, TIME_FORMATS)
        if is_numeric(target):
            if "percent" in name:
                return text.str.replace_all(r"[%,\s]", "").cast(pl.Float64, strict=False) / 100
            if is_integer(target):
                # Straight to integer first so long ids keep every digit.
                direct = text.str.replace_all(_NUMBER_NOISE, "").cast(target, strict=False)
                return pl.coalesce([direct, number_from_text(text).cast(target, strict=False)])
            return number_from_text(text).cast(target, strict=False)

    if target == pl.Time and isinstance(source, pl.Datetime):
        return expr.dt.time()
    if target == pl.Date and isinstance(source, pl.Datetime):
        return expr.dt.date()
    if is_numeric(source) and target in (pl.Date, pl.Time):
        return cast_expr(expr.cast(pl.String, strict=False), pl.String, target)
    return expr.cast(target, strict=False)


def _to_json_text(value: Any) -> Optional[str]:
    import json
    from app.utils.json_safe import json_safe
    return None if value is None else json.dumps(json_safe(value), ensure_ascii=False)


def flatten_nested(df: pl.DataFrame) -> pl.DataFrame:
    """Write lists and structs as JSON text, for targets that only hold plain values."""
    casts = []
    for col, dtype in df.schema.items():
        if is_nested(dtype):
            casts.append(cast_expr(pl.col(col), dtype, pl.String).alias(col))
        elif dtype == pl.Binary:
            casts.append(pl.col(col).bin.encode("base64").alias(col))
        elif isinstance(dtype, pl.Duration):
            casts.append(pl.col(col).dt.to_string("iso").alias(col))
    return df.with_columns(casts) if casts else df


def common_type(dtypes: Iterable[Any]) -> Any:
    """The narrowest type every given type fits in without losing data."""
    kinds = [t for t in dict.fromkeys(dtypes) if t != pl.Null]
    if not kinds:
        return pl.Null
    if len(kinds) == 1:
        return kinds[0]
    if all(is_integer(t) for t in kinds):
        return pl.Decimal(38, 0) if pl.UInt64 in kinds else pl.Int64
    if all(is_integer(t) or isinstance(t, pl.Decimal) for t in kinds):
        return pl.Decimal(38, max(t.scale for t in kinds if isinstance(t, pl.Decimal)))
    if all(is_numeric(t) for t in kinds):
        return pl.Float64
    if all(t == pl.Date or isinstance(t, pl.Datetime) for t in kinds):
        return pl.Datetime("us")
    return pl.String


def align_frames(frames: list, columns: Optional[list] = None) -> tuple:
    """Give same-named columns one common type. Returns (frames, names of columns that changed)."""
    seen: dict = {}
    for df in frames:
        for col, dtype in df.schema.items():
            seen.setdefault(col, []).append(dtype)
    targets = {c: common_type(ts) for c, ts in seen.items() if len(set(ts)) > 1 and (columns is None or c in columns)}
    out = [df.with_columns([cast_expr(pl.col(c), df.schema[c], t).alias(c)
                            for c, t in targets.items() if c in df.columns and df.schema[c] != t])
           for df in frames]
    changed = [c for c, t in targets.items() if any(x not in (t, pl.Null) for x in seen[c])]
    return out, changed
