from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode
from app.utils.dtypes import is_numeric, is_string


class CleansingNode(BaseNode):
    MANIFEST = {
        "id": "data_cleansing",
        "name": "Cleanse",
        "category": "prep",
        "icon": "Sparkles",
        "description": "Fix the usual mess: blanks, stray spaces, punctuation and mixed case.",
        "ui_schema": [
            {"field": "remove_null_rows", "type": "boolean", "label": "Remove rows that are completely empty", "default": False},
            {"field": "remove_null_columns", "type": "boolean", "label": "Remove columns that are completely empty", "default": False},
            {"field": "columns", "type": "column_multi_select", "label": "Columns to Cleanse", "default": []},
            {"field": "replace_nulls_string", "type": "boolean", "label": "Text: replace empty values with blank text", "default": False},
            {"field": "replace_nulls_numeric", "type": "boolean", "label": "Numbers: replace empty values with 0", "default": False},
            {"field": "trim_whitespace", "type": "boolean", "label": "Trim spaces at the start and end", "default": False},
            {"field": "collapse_whitespace", "type": "boolean", "label": "Turn tabs, line breaks and repeated spaces into one space", "default": False},
            {"field": "remove_whitespace", "type": "boolean", "label": "Remove all spaces", "default": False},
            {"field": "remove_punctuation", "type": "boolean", "label": "Remove punctuation", "default": False},
            {"field": "remove_numbers", "type": "boolean", "label": "Remove digits", "default": False},
            {"field": "remove_letters", "type": "boolean", "label": "Remove letters", "default": False},
            {"field": "string_case", "type": "select", "label": "Change Case", "options": ["None", "Uppercase", "Lowercase", "Titlecase"], "default": "None"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols = self.columns("columns")
        self.require_columns(df, cols)
        exprs = []
        for col in cols:
            dtype, expr = df.schema[col], pl.col(col)
            if is_string(dtype):
                expr = expr.cast(pl.String)
                # Patterns cover accented and non-Latin letters too.
                for setting, pattern, new in (("remove_punctuation", r"[^\p{L}\p{M}\p{N}\s]", ""), ("remove_numbers", r"\p{N}+", ""),
                                              ("remove_letters", r"[\p{L}\p{M}]+", ""), ("collapse_whitespace", r"\s+", " "),
                                              ("remove_whitespace", r"\s+", "")):
                    if self.flag(setting):
                        expr = expr.str.replace_all(pattern, new)
                if self.flag("trim_whitespace"):
                    expr = expr.str.strip_chars()
                case = self.text("string_case", "None")
                if case in ("Uppercase", "Lowercase", "Titlecase"):
                    expr = getattr(expr.str, f"to_{case.lower()}")()
                if self.flag("replace_nulls_string"):
                    expr = expr.fill_null("")
            elif is_numeric(dtype) and self.flag("replace_nulls_numeric"):
                expr = expr.fill_null(0)
                if dtype.is_float():
                    expr = expr.fill_nan(0)
            exprs.append(expr.alias(col))
        if exprs:
            df = df.with_columns(exprs)
        empty = lambda c, t: (pl.col(c).is_null() | (pl.col(c).cast(pl.String).str.strip_chars() == "")) if is_string(t) else pl.col(c).is_null()
        if self.flag("remove_null_rows") and df.width:
            before = df.height
            df = df.filter(~pl.all_horizontal([empty(c, t) for c, t in df.schema.items()]))
            self.log(f"Removed {before - df.height:,} empty rows.")
        if self.flag("remove_null_columns") and df.height:
            flags = df.select([empty(c, t).all().alias(c) for c, t in df.schema.items()]).row(0, named=True)
            gone = [c for c, is_empty in flags.items() if is_empty]
            df = df.drop(gone)
            self.log(f"Removed empty columns: {', '.join(gone) or 'none'}.")
        if not exprs and not self.flag("remove_null_rows") and not self.flag("remove_null_columns"):
            self.log("Nothing is switched on, so the data is unchanged.")
        return df
