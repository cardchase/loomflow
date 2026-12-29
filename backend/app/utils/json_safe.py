"""Turn any value a DataFrame can hold into something JSON can carry."""
import base64
import datetime as dt
import decimal
import math
from typing import Any, Dict, List

import polars as pl

# Beyond this JavaScript numbers silently lose digits, so ids would change on screen.
MAX_SAFE_INTEGER = 2 ** 53 - 1


def json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, int):
        return value if abs(value) <= MAX_SAFE_INTEGER else str(value)
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, decimal.Decimal):
        if not value.is_finite():
            return None
        return float(value) if len(value.normalize().as_tuple().digits) <= 15 else str(value)
    if isinstance(value, dt.datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, (dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, dt.timedelta):
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return base64.b64encode(value[:256]).decode("ascii")
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [json_safe(v) for v in value]
    if isinstance(value, pl.Series):
        return [json_safe(v) for v in value.to_list()]
    return str(value)


def rows_json_safe(df: pl.DataFrame) -> List[Dict[str, Any]]:
    return [{k: json_safe(v) for k, v in row.items()} for row in df.iter_rows(named=True)]
