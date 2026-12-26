from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.readers import DELIMITERS


class TextToColumnsNode(BaseNode):
    MANIFEST = {
        "id": "text_to_columns", "name": "Text to Columns", "category": "parse", "icon": "SplitSquareHorizontal",
        "description": "Split a column on a delimiter, into new columns or into rows.",
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "Column to Split", "default": "", "required": True},
            {"field": "delimiter", "type": "string", "label": "Delimiter", "default": ",", "help": "\\t is a tab and \\n is a new line."},
            {"field": "mode", "type": "select", "label": "Split Into", "default": "columns", "options": [{"label": "Columns", "value": "columns"}, {"label": "Rows", "value": "rows"}]},
            {"field": "max_columns", "type": "number", "label": "Number of Columns", "default": None, "min": 1, "placeholder": "As many as needed", "show_if": {"mode": ["columns"]}},
            {"field": "extra", "type": "select", "label": "If There Are More Parts", "default": "last", "show_if": {"mode": ["columns"]},
             "options": [{"label": "Leave the rest in the last column", "value": "last"}, {"label": "Drop them", "value": "drop"}]},
            {"field": "prefix", "type": "string", "label": "New Column Name", "default": "", "placeholder": "Uses the column's name", "show_if": {"mode": ["columns"]}},
            {"field": "trim", "type": "boolean", "label": "Trim spaces around each part", "default": True},
            {"field": "keep_original", "type": "boolean", "label": "Keep the original column", "default": True, "show_if": {"mode": ["columns"]}},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column, raw = self.text("column"), str(self.param("delimiter", ","))
        if not column or raw == "":
            raise ConfigurationError("Choose a column and a delimiter.")
        self.require_columns(df, [column])
        sep = {"\\n": "\n"}.get(raw, DELIMITERS.get(raw, raw))
        trim = (lambda e: e.str.strip_chars()) if self.flag("trim", True) else (lambda e: e)
        text = pl.col(column).cast(pl.String)
        if self.text("mode", "columns") == "rows":
            return df.with_columns(text.str.split(sep).alias(column)).explode(column).with_columns(trim(pl.col(column)).alias(column))
        limit = int(self.number("max_columns", 0) or 0)
        widest = df.select((text.str.count_matches(sep, literal=True) + 1).max()).item() or 1
        count = limit or widest
        if count > 1000:
            raise ConfigurationError(f"This would make {count:,} columns. Set a number of columns, or split into rows.")
        if limit and self.text("extra", "last") == "last":
            parts = text.str.splitn(sep, count).struct.rename_fields([str(i) for i in range(count)])
        else:
            parts = text.str.split(sep).list.to_struct(fields=[str(i) for i in range(count)])
        prefix = self.text("prefix") or column
        names = [f"{prefix}{i + 1}" for i in range(count)]
        clash = [n for n in names if n in df.columns]
        if clash:
            raise ConfigurationError(f"The data already has a column called '{clash[0]}'. Choose another name for the new columns.")
        out = df.with_columns([trim(parts.struct.field(str(i)).cast(pl.String)).alias(n) for i, n in enumerate(names)])
        return out if self.flag("keep_original", True) else out.drop(column)
