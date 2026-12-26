import datetime as dt
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError

LIMIT = 50_000_000


class GenerateRowsNode(BaseNode):
    MANIFEST = {
        "id": "generate_rows", "name": "Generate Rows", "category": "prep", "icon": "ListPlus",
        "description": "Make a list of numbers or dates, such as a calendar table. With an input, the list is repeated for every row.",
        "inputs": [{"id": "input", "label": "Input", "optional": True}],
        "ui_schema": [
            {"field": "kind", "type": "select", "label": "Make", "default": "numbers", "options": [{"label": "Numbers", "value": "numbers"}, {"label": "Dates", "value": "dates"}]},
            {"field": "column_name", "type": "string", "label": "Column Name", "default": "Value"},
            {"field": "start", "type": "string", "label": "From", "default": "1", "help": "Dates look like 2026-01-31. [Column] uses a value from the input."},
            {"field": "end", "type": "string", "label": "To", "default": "10"},
            {"field": "step", "type": "string", "label": "Step", "default": "1"},
            {"field": "unit", "type": "select", "label": "Step Unit", "options": ["day", "week", "month", "quarter", "year"], "default": "day", "show_if": {"kind": ["dates"]}},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = inputs.get("input")
        name = self.text("column_name") or "Value"
        base = df if df is not None else pl.DataFrame({"__one": [1]})
        if name in base.columns:
            raise ConfigurationError(f"The data already has a column called '{name}'.")
        dates = self.text("kind", "numbers") == "dates"
        ends = [self._bound(base, key, dates) for key in ("start", "end")]
        step = self.number("step", 1)
        if step == 0 or (dates and (step < 0 or step != int(step))):
            raise ConfigurationError("The step must be a whole number above 0 for dates, and not 0 for numbers.")
        if base.height == 0:
            return base.with_columns(pl.lit(None, dtype=pl.Date if dates else pl.Int64).alias(name))
        if dates:
            interval = f"{int(step)}{dict(day='d', week='w', month='mo', quarter='q', year='y')[self.text('unit', 'day')]}"
            values = pl.date_ranges("__a", "__b", interval)
        else:
            whole = step == int(step) and all(bool(((s == s.floor()) | s.is_null()).all()) for s in ends)
            # Counting steps instead of adding them up keeps 0.1, 0.2, 0.3 exact.
            count = (((pl.col("__b") - pl.col("__a")) / step + 1e-9).floor() + 1).clip(0).cast(pl.Int64)
            total = pl.DataFrame([ends[0].alias("__a"), ends[1].alias("__b")]).select(count.sum()).item() or 0
            if total > LIMIT:
                raise ConfigurationError(f"This would make {total:,} rows, which is too many.")
            values = pl.int_ranges(0, count)
        out = base.with_columns(ends[0].alias("__a"), ends[1].alias("__b")).with_columns(values.alias(name)).explode(name)
        if not dates:
            number = (pl.col("__a") + pl.col(name) * step).round(10)
            out = out.with_columns((number.cast(pl.Int64) if whole else number).alias(name))
        return out.drop([c for c in ("__a", "__b", "__one") if c in out.columns])

    def _bound(self, base: pl.DataFrame, key: str, dates: bool) -> pl.Series:
        raw = self.text(key)
        label = "From" if key == "start" else "To"
        if raw.startswith("[") and raw.endswith("]"):
            self.require_columns(base, [raw[1:-1]])
            from app.utils.dtypes import cast_expr
            target = pl.Date if dates else pl.Float64
            return base.select(cast_expr(pl.col(raw[1:-1]), base.schema[raw[1:-1]], target).alias(key))[key]
        try:
            value: Any = dt.date.fromisoformat(raw) if dates else float(raw)
        except ValueError:
            raise ConfigurationError(f"'{raw}' in '{label}' is not a {'date like 2026-01-31' if dates else 'number'}.")
        return pl.Series(key, [value] * base.height, dtype=pl.Date if dates else pl.Float64)
