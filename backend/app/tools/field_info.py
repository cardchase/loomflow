from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode


def distinct(series: pl.Series) -> Any:
    try:
        return series.drop_nulls().n_unique()
    except Exception:
        return None  # Some nested types can't be compared.


class FieldInfoNode(BaseNode):
    MANIFEST = {
        "id": "fieldInfo",
        "name": "Field Info",
        "description": "List the columns: name, type, gaps and an example value.",
        "icon": "Info",
        "category": "investigation",
        "ui_schema": [],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        rows = []
        for name in df.columns:
            series = df[name]
            first = series.drop_nulls().head(1).to_list()
            sample = str(first[0]) if first else None
            filled = (df.height - series.null_count()) / df.height * 100 if df.height else 0
            rows.append((name, str(series.dtype), self.upstream_semantic_metadata.get(name, "standard"), df.height, series.null_count(),
                         f"{filled:.2f}%", distinct(series), sample[:47] + "..." if sample and len(sample) > 50 else sample))
        return pl.DataFrame(rows, orient="row", schema={
            "Name": pl.String, "Type": pl.String, "Semantic_Type": pl.String, "Total_Rows": pl.Int64, "Null_Count": pl.Int64,
            "Fill_Rate": pl.String, "Unique_Values": pl.Int64, "Sample_Value": pl.String})
