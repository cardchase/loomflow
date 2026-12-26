import hashlib
import hmac
from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, is_numeric


class MaskDataNode(BaseNode):
    MANIFEST = {
        "id": "mask_data", "name": "Mask Personal Data", "category": "quality", "icon": "EyeOff",
        "description": "Hide names, emails, phone numbers and other personal data before sharing.",
        "ui_schema": [
            {"field": "columns", "type": "column_multi_select", "label": "Columns", "default": []},
            {"field": "method", "type": "select", "label": "How", "default": "partial",
             "options": [{"label": "Hide all but the last 4 characters", "value": "partial"}, {"label": "Keep the first letter and email domain", "value": "email"},
                         {"label": "Replace with a code, same value gives same code", "value": "hash"}, {"label": "Replace with ***", "value": "redact"},
                         {"label": "Round dates to the year, numbers to tens", "value": "generalise"}, {"label": "Remove the columns", "value": "drop"}]},
            {"field": "secret", "type": "password", "label": "Secret for the Codes", "default": "", "show_if": {"method": ["hash"]},
             "help": "Needed, because without a secret, codes for emails and phone numbers can be guessed. Use the same secret to join masked tables."},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols, method = self.columns("columns"), self.text("method", "partial")
        if not cols:
            raise ConfigurationError("Choose the columns to mask.")
        self.require_columns(df, cols)
        if method == "drop":
            return df.drop(cols)
        secret = self.secret("secret").encode()
        if method == "hash" and not secret:
            raise ConfigurationError("Enter a secret for the codes. Any long phrase works.")
        exprs = []
        for col in cols:
            dtype, e = df.schema[col], pl.col(col)
            text = cast_expr(e, dtype, pl.String)
            if method == "partial":
                size = text.str.len_chars().cast(pl.Int64)
                # Short values are hidden completely, since their last 4 characters would be most of them.
                show = pl.when(size >= 8).then(4).otherwise(0)
                new = pl.concat_str([pl.lit("*").repeat_by(size - show).list.join(""), text.str.tail(show)])
            elif method == "email":
                new = pl.when(text.str.contains("@", literal=True)).then(text.str.replace(r"^(.)[^@]*", "${1}***")).otherwise(text.str.replace(r"(?s)^(.).*", "${1}***"))
            elif method == "hash":
                codes = {v: hmac.new(secret, v.encode(), hashlib.sha256).hexdigest()[:16] for v in df.select(text.alias("x"))["x"].drop_nulls().unique()}
                new = text.replace_strict(codes, default=None, return_dtype=pl.String)
            elif method == "generalise":
                if dtype.is_temporal() and dtype != pl.Time:
                    new = e.dt.year()
                elif is_numeric(dtype):
                    new = (e / 10).floor().cast(pl.Int64) * 10
                else:
                    raise ConfigurationError(f"'{col}' is text. Only dates and numbers can be rounded.")
            else:
                new = pl.when(e.is_not_null()).then(pl.lit("***"))
            exprs.append(new.alias(col))
        return df.with_columns(exprs)
