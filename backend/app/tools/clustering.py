from typing import Any, Dict

import numpy as np
import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils import ml
from app.utils.dtypes import is_numeric


class ClusteringNode(BaseNode):
    MANIFEST = {
        "id": "clustering", "name": "Find Groups", "category": "datascience", "icon": "Group",
        "description": "Sort similar rows into groups, such as types of customer, without telling it what to look for (k-means).",
        "outputs": [{"id": "output", "label": "Rows with groups", "short": "G"}, {"id": "summary", "label": "What each group is like", "short": "S"}],
        "ui_schema": [
            {"field": "columns", "type": "column_multi_select", "label": "Compare Rows By", "default": [], "help": "Number columns. They are scaled, so large numbers don't drown out small ones."},
            {"field": "clusters", "type": "number", "label": "Number of Groups", "default": None, "min": 2, "placeholder": "Find the best number"},
            {"field": "seed", "type": "number", "label": "Random Seed", "default": 42, "advanced": True},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        from sklearn.cluster import KMeans
        from sklearn.metrics import silhouette_score
        from sklearn.preprocessing import StandardScaler
        df, cols = self.input_frame(inputs), self.columns("columns")
        if not cols:
            raise ConfigurationError("Choose the columns to compare rows by.")
        self.require_columns(df, cols)
        for col in cols:
            if not is_numeric(df.schema[col]):
                raise ConfigurationError(f"'{col}' is not a number.")
        usable = df.select(pl.all_horizontal([pl.col(c).cast(pl.Float64).is_finite().fill_null(False) for c in cols]).alias("u"))["u"]
        rows = df.filter(usable)
        if rows.height < df.height:
            self.log(f"{df.height - rows.height:,} rows with an empty value have no group.")
        ml.check_rows(rows.height, 4)
        X = StandardScaler().fit_transform(rows.select(pl.col(cols).cast(pl.Float64)).to_numpy())
        seed, distinct = int(self.number("seed", 42)), len(np.unique(X, axis=0))
        fit = lambda k: KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X)
        wanted = int(self.number("clusters", 0) or 0)
        score = lambda m: silhouette_score(X, m.labels_, sample_size=min(5000, len(X)), random_state=seed)
        if distinct < 3 or wanted > distinct:
            raise ConfigurationError(f"There are only {distinct} different rows, which is too few for that many groups.")
        if wanted:
            if wanted < 2:
                raise ConfigurationError("Choose at least 2 groups.")
            best = fit(wanted)
            quality = score(best) if wanted < len(X) else None
        else:
            best, quality = None, -2.0
            for k in range(2, min(10, distinct - 1, len(X) - 1) + 1):
                self.check_cancelled()
                model = fit(k)
                if score(model) > quality:
                    best, quality = model, score(model)
        if quality is not None:
            word = "clear" if quality >= .5 else "reasonable" if quality >= .25 else "weak, so treat them with care"
            self.log(f"Made {best.n_clusters} groups. Separation {quality:.2f} out of 1: {word}.")
        # Number the groups from largest to smallest, so the names are stable.
        sizes = np.bincount(best.labels_)
        name = {old: new + 1 for new, old in enumerate(np.argsort(-sizes, kind="stable"))}
        labels = iter([name[v] for v in best.labels_])
        out = df.with_columns(pl.Series("Group", [next(labels) if u else None for u in usable], dtype=pl.Int64))
        summary = out.drop_nulls("Group").group_by("Group").agg([pl.len().cast(pl.Int64).alias("Rows")] + [pl.col(c).mean().round(4).alias(f"Average_{c}") for c in cols]).sort("Group")
        return {"output": out, "summary": summary}
