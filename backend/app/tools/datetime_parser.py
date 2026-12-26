from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr
from app.utils.expressions import date_format

CHOICES = ["Auto-Infer", "yyyy-MM-dd", "yyyy/MM/dd", "dd-MM-yyyy", "dd/MM/yyyy", "MM/dd/yyyy", "MM-dd-yyyy", "dd MMM yyyy", "MMM dd, yyyy",
           "dddd, dd MMMM yyyy", "HH:mm:ss", "yyyy-MM-dd HH:mm:ss", "dd/MM/yyyy HH:mm:ss", "MM/dd/yyyy HH:mm:ss", "Custom"]


class DateTimeNode(BaseNode):
    MANIFEST = {
        "id": "datetime",
        "name": "Date Time",
        "category": "parse",
        "icon": "CalendarClock",
        "description": "Turn text into real dates, or dates into text in the format you want.",
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "Column", "default": "", "required": True},
            {"field": "action", "type": "select", "label": "Convert", "options": ["String to Date/Time", "Date/Time to String"], "default": "String to Date/Time"},
            {"field": "format", "type": "select", "label": "Format of the Text", "options": CHOICES, "default": "Auto-Infer"},
            {"field": "custom_format", "type": "string", "label": "Custom Format", "default": "", "show_if": {"format": ["Custom"]},
             "placeholder": "e.g. dd.MM.yyyy or %d.%m.%Y"},
            {"field": "output_column", "type": "string", "label": "New Column Name", "default": "", "placeholder": "Leave empty to replace the column"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column = self.text("column")
        if not column:
            raise ConfigurationError("Choose a column.")
        self.require_columns(df, [column])
        choice = self.text("format", "Auto-Infer")
        if choice == "Custom":
            fmt = date_format(self.text("custom_format"))
            if not fmt:
                raise ConfigurationError("Enter a custom format.")
        else:
            fmt = None if choice == "Auto-Infer" else date_format(choice)
        dtype, col, target = df.schema[column], pl.col(column), self.text("output_column") or column

        if self.text("action", "String to Date/Time") == "Date/Time to String":
            if not dtype.is_temporal():
                parsed = cast_expr(col.cast(pl.String), pl.String, pl.Datetime("us"))
                if df.height and df.select(parsed.alias("x"))["x"].null_count() > df[column].null_count():
                    raise ConfigurationError(f"'{column}' is not a date yet. Convert it with 'String to Date/Time' first.")
                col, dtype = parsed, pl.Datetime("us")
            default = "%H:%M:%S" if dtype == pl.Time else "%Y-%m-%d" if dtype == pl.Date else "%Y-%m-%d %H:%M:%S"
            if dtype == pl.Date and fmt and any(c in fmt for c in ("%H", "%M", "%S", "%I")):
                col = col.cast(pl.Datetime("us"))
            return df.with_columns(col.dt.to_string(fmt or default).alias(target))

        if dtype.is_temporal():
            self.log(f"'{column}' is already {dtype}.")
            return df.with_columns(col.alias(target))
        text = col.cast(pl.String).str.strip_chars()
        if fmt is None:
            parsed = df.select(cast_expr(text, pl.String, pl.Datetime("us")).alias("x"))["x"]
            only_dates = self._no_times(parsed)
            result = parsed.cast(pl.Date) if only_dates else parsed
            if self._ambiguous(df[column]):
                self.log("Warning: these dates can be read as day/month or month/day. Day first was used. Pick a format to be sure.")
        else:
            has_date = any(c in fmt for c in ("%d", "%m", "%Y", "%y", "%b", "%B", "%j"))
            has_time = any(c in fmt for c in ("%H", "%I", "%M", "%S", "%T"))
            kind = pl.Time if not has_date else pl.Datetime("us") if has_time else pl.Date
            result = df.select(text.str.strptime(kind, fmt, strict=False).alias("x"))["x"]
        filled = int((df[column].cast(pl.String).str.strip_chars().fill_null("") != "").sum())
        lost = filled - (len(result) - result.null_count())
        if filled and lost == filled:
            raise ConfigurationError(f"None of the values in '{column}' fit the format {choice}. The first one is '{df[column].drop_nulls()[0]}'.")
        if lost > 0:
            self.log(f"Warning: {lost:,} values did not fit the format and are now empty.")
        return df.with_columns(result.alias(target))

    @staticmethod
    def _no_times(parsed: pl.Series) -> bool:
        values = parsed.drop_nulls()
        return bool((values == values.dt.truncate("1d")).all())

    @staticmethod
    def _ambiguous(series: pl.Series) -> bool:
        parts = series.cast(pl.String).drop_nulls().str.extract_groups(r"^\s*(\d{1,2})[/\-.](\d{1,2})[/\-.]\d{4}").struct
        first, second = parts.field("1").cast(pl.Int64), parts.field("2").cast(pl.Int64)
        return first.drop_nulls().len() > 0 and (first.max() or 0) <= 12 and (second.max() or 0) <= 12
