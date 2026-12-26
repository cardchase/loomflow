from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class SelectRecordsNode(BaseNode):
    MANIFEST = {
        "id": "select_records", "name": "Select Records", "category": "prep", "icon": "ListChecks",
        "description": "Keep rows by their position, such as rows 2 to 50 and everything from 100.",
        "ui_schema": [{"field": "ranges", "type": "textarea", "label": "Rows to Keep", "default": "1-100", "placeholder": "3\n10-20\n50+",
                       "help": "One per line or separated by commas: 3, 10-20, -5 (the first five), 50+ (50 and after)."}],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        row, keep = pl.int_range(1, pl.len() + 1), None
        for part in (p.strip() for p in str(self.param("ranges", "")).replace("\n", ",").split(",")):
            if not part:
                continue
            try:
                if part.endswith("+"):
                    test = row >= int(part[:-1])
                elif part.startswith("-"):
                    test = row <= int(part[1:])
                elif "-" in part:
                    low, high = part.split("-", 1)
                    test = row.is_between(int(low), int(high))
                else:
                    test = row == int(part)
            except ValueError:
                raise ConfigurationError(f"'{part}' is not a row number or range. Use 3, 10-20, -5 or 50+.")
            keep = test if keep is None else keep | test
        if keep is None:
            raise ConfigurationError("Enter the rows to keep.")
        return df.filter(keep)
