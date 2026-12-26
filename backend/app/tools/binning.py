from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import is_numeric


class BinningNode(BaseNode):
    MANIFEST = {
        "id": "binning", "name": "Tile / Bins", "category": "prep", "icon": "ChartColumnStacked",
        "description": "Put numbers into groups: equal counts (quartiles, deciles), equal ranges, or your own cut points such as age bands.",
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "Number Column", "default": "", "required": True},
            {"field": "method", "type": "select", "label": "Make", "default": "equal_records",
             "options": [{"label": "Groups with equal numbers of rows", "value": "equal_records"}, {"label": "Ranges of equal width", "value": "equal_width"},
                         {"label": "My own cut points", "value": "custom"}]},
            {"field": "tiles", "type": "number", "label": "How Many", "default": 4, "min": 1, "show_if": {"method": ["equal_records", "equal_width"]}},
            {"field": "breaks", "type": "string", "label": "Cut Points", "default": "", "placeholder": "18, 35, 65", "show_if": {"method": ["custom"]}, "help": "Each group includes its lower number: 18, 35 gives <18, 18 to <35, 35+."},
            {"field": "group_by", "type": "column_multi_select", "label": "Separately for Each", "default": [], "show_if": {"method": ["equal_records"]}},
            {"field": "output_column", "type": "string", "label": "Output Column", "default": "Tile"},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        column, name, method = self.text("column"), self.text("output_column") or "Tile", self.text("method", "equal_records")
        if not column:
            raise ConfigurationError("Choose a number column.")
        self.require_columns(df, [column])
        if not is_numeric(df.schema[column]):
            raise ConfigurationError(f"'{column}' is not a number.")
        count, col = int(self.number("tiles", 4, minimum=1)), pl.col(column)
        if method == "equal_records":
            groups = self.columns("group_by")
            self.require_columns(df, groups)
            over = (lambda e: e.over(groups)) if groups else (lambda e: e)
            tile = (over(col.rank("ordinal")).cast(pl.Int64) - 1) * count // over(col.count()).cast(pl.Int64) + 1
            return df.with_columns(tile.alias(name))
        if method == "equal_width":
            low, high = df[column].min(), df[column].max()
            if low is None:
                return df.with_columns(pl.lit(None, dtype=pl.Int64).alias(name), pl.lit(None, dtype=pl.String).alias(f"{name}_Range"))
            width = (high - low) / count or 1
            breaks = [low + width * i for i in range(1, count)]
            last = high
        else:
            try:
                breaks = sorted({float(b) for b in self.text("breaks").split(",") if b.strip()})
            except ValueError:
                raise ConfigurationError("Cut points are numbers separated by commas, such as 18, 35, 65.")
            if not breaks:
                raise ConfigurationError("Enter at least one cut point.")
            low = last = None
        show = lambda v: f"{v:.6g}"
        labels = [f"<{show(breaks[0])}" if low is None else f"{show(low)} to <{show(breaks[0])}"] if breaks else [f"{show(low)} to {show(last)}"]
        labels += [f"{show(a)} to <{show(b)}" for a, b in zip(breaks, breaks[1:])]
        if breaks:
            labels.append(f"{show(breaks[-1])}+" if last is None else f"{show(breaks[-1])} to {show(last)}")
        index = pl.sum_horizontal([(col >= b).cast(pl.Int64) for b in breaks]) if breaks else pl.lit(0, dtype=pl.Int64)
        index = pl.when(col.is_not_null()).then(index)
        return df.with_columns((index + 1).alias(name), index.replace_strict(dict(enumerate(labels)), return_dtype=pl.String, default=None).alias(f"{name}_Range"))
