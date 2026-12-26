from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class LLMChunkerNode(BaseNode):
    MANIFEST = {
        "id": "llm_chunker",
        "name": "LLM Chunker",
        "category": "ai",
        "icon": "Blocks",
        "description": "Pack several rows of text into one, so an AI tool needs fewer calls.",
        "ui_schema": [
            {"field": "chunk_size", "type": "number", "label": "Rows per Chunk", "default": 10, "min": 1},
            {"field": "columns_to_chunk", "type": "column_multi_select", "label": "Columns to Combine", "default": []},
            {"field": "row_separator", "type": "select", "label": "Put Between Rows", "default": "\\n",
             "options": [{"label": "New line", "value": "\\n"}, {"label": "Blank line", "value": "\\n\\n"}, {"label": "Comma", "value": ", "}, {"label": "Pipe", "value": " | "}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        cols = self.columns("columns_to_chunk")
        if not cols:
            raise ConfigurationError("Choose the columns to combine.")
        self.require_columns(df, cols)
        size = int(self.number("chunk_size", 10, minimum=1))
        separator = str(self.param("row_separator", "\\n")).replace("\\n", "\n")
        chunk = (pl.int_range(pl.len()) // size).alias("Chunk_ID")
        return df.group_by(chunk, maintain_order=True).agg(
            [pl.col(c).cast(pl.String).str.join(separator).alias(c) for c in cols] + [pl.len().cast(pl.Int64).alias("Rows_in_Chunk")])
