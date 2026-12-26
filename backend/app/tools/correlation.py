from typing import Any, Dict

import numpy as np
import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import is_numeric


class CorrelationNode(BaseNode):
    MANIFEST = {
        "id": "correlation", "name": "Correlation", "category": "investigation", "icon": "Grid3x3",
        "description": "Measure how number columns move together, from -1 to 1, and whether that could be chance.",
        "outputs": [{"id": "pairs", "label": "Pairs", "short": "P"}, {"id": "matrix", "label": "Matrix", "short": "M"}],
        "ui_schema": [
            {"field": "columns", "type": "column_multi_select", "label": "Number Columns", "default": [], "help": "Leave empty for all of them."},
            {"field": "method", "type": "select", "label": "Method", "default": "pearson",
             "options": [{"label": "Pearson (straight-line link)", "value": "pearson"}, {"label": "Spearman (any steady rise or fall)", "value": "spearman"}]},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        from scipy import stats
        df = self.input_frame(inputs)
        cols = self.columns("columns")
        self.require_columns(df, cols)
        bad = [c for c in cols if not is_numeric(df.schema[c])]
        if bad:
            raise ConfigurationError(f"{', '.join(bad)} is not a number.")
        cols = cols or [c for c, t in df.schema.items() if is_numeric(t)]
        if len(cols) < 2:
            raise ConfigurationError("Correlation needs at least two number columns.")
        test = stats.pearsonr if self.text("method", "pearson") == "pearson" else stats.spearmanr
        data = {c: df[c].cast(pl.Float64).fill_nan(None).to_numpy() for c in cols}
        grid, pairs = {c: {c: 1.0} for c in cols}, []
        for i, a in enumerate(cols):
            for b in cols[i + 1:]:
                keep = ~(np.isnan(data[a]) | np.isnan(data[b]))
                x, y, r, p = data[a][keep], data[b][keep], None, None
                if len(x) >= 3 and np.ptp(x) > 0 and np.ptp(y) > 0:
                    result = test(x, y)
                    r, p = float(result.statistic), float(result.pvalue)
                grid[a][b] = grid[b][a] = r
                size = abs(r) if r is not None else 0
                word = "Not enough data" if r is None else "Not significant" if p >= .05 else \
                    f"{'Very strong' if size >= .9 else 'Strong' if size >= .7 else 'Moderate' if size >= .4 else 'Weak'} {'positive' if r > 0 else 'negative'}"
                pairs.append((a, b, r, p, int(keep.sum()), word))
        table = pl.DataFrame(pairs, orient="row", schema={"Column_A": pl.String, "Column_B": pl.String, "Correlation": pl.Float64, "P_Value": pl.Float64, "Rows": pl.Int64, "Reading": pl.String})
        self.log("A correlation shows that two things move together. It does not show that one causes the other.")
        return {"pairs": table.sort(pl.col("Correlation").abs(), descending=True, nulls_last=True, maintain_order=True),
                "matrix": pl.DataFrame({"Column": cols, **{c: pl.Series([grid[r][c] for r in cols], dtype=pl.Float64) for c in cols}})}
