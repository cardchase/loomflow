from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError


class FuzzyMatchNode(BaseNode):
    MANIFEST = {
        "id": "fuzzy_match", "name": "Fuzzy Match", "category": "quality", "icon": "Waypoints",
        "description": "Match names that are spelled differently, such as 'Acme Ltd' and 'ACME Limited', between two tables or inside one.",
        "inputs": [{"id": "input", "label": "Data", "short": "A"}, {"id": "lookup", "label": "Compare with", "short": "B", "optional": True}],
        "outputs": [{"id": "output", "label": "Matches", "short": "M"}, {"id": "unmatched", "label": "No match", "short": "N"}],
        "ui_schema": [
            {"field": "column", "type": "column_select", "label": "Column to Match", "default": "", "required": True},
            {"field": "lookup_column", "type": "column_select", "source": "lookup", "label": "Column to Compare With", "default": "", "help": "Leave the second input empty to find likely duplicates inside one table."},
            {"field": "threshold", "type": "number", "label": "Lowest Score to Accept (0 to 100)", "default": 85, "min": 0, "max": 100},
            {"field": "method", "type": "select", "label": "Compare", "default": "words",
             "options": [{"label": "Words in any order", "value": "words"}, {"label": "Letter by letter", "value": "letters"}]},
            {"field": "best_only", "type": "boolean", "label": "Only the best match for each row", "default": True},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        from rapidfuzz import fuzz, process, utils
        df, other = self.input_frame(inputs), inputs.get("lookup")
        column = self.text("column")
        if not column:
            raise ConfigurationError("Choose the column to match.")
        self.require_columns(df, [column])
        inside = other is None
        key = column if inside else self.text("lookup_column") or column
        other = df if inside else other
        self.require_columns(other, [key], "comparison column")
        if df.height * other.height > 400_000_000:
            raise ConfigurationError(f"This compares {df.height:,} rows with {other.height:,}, which takes too long. Filter the data or remove duplicates first.")
        left, right = [[utils.default_process(v) if v else "" for v in t[c].cast(pl.String).to_list()] for t, c in ((df, column), (other, key))]
        scorer = fuzz.token_sort_ratio if self.text("method", "words") == "words" else fuzz.ratio
        limit = self.number("threshold", 85, minimum=0)

        pairs = []
        for start in range(0, len(left), 500):
            self.check_cancelled()
            scores = process.cdist(left[start:start + 500], right, scorer=scorer, score_cutoff=max(limit, 0.01), workers=-1)
            for offset, line in enumerate(scores):
                i = start + offset
                if not left[i]:
                    continue
                hits = [(float(line[j]), int(j)) for j in line.nonzero()[0] if right[j] and (not inside or j > i)]
                if self.flag("best_only", True) and hits:
                    hits = [max(hits, key=lambda h: (h[0], -h[1]))]
                pairs += [(i, j, round(score, 1)) for score, j in sorted(hits, key=lambda h: (-h[0], h[1]))]
        index = pl.DataFrame(pairs, schema={"i": pl.UInt32, "j": pl.UInt32, "Match_Score": pl.Float64}, orient="row")
        a, b = df[index["i"]], other[index["j"]]
        names = {c: f"{c}_match" if c in a.columns else c for c in b.columns}
        used = set(index["i"]) | (set(index["j"]) if inside else set())
        rest = df.with_row_index("__i").filter(~pl.col("__i").is_in(list(used))).drop("__i")
        self.log(f"{index.height:,} matches with a score of {limit:g} or more.")
        return {"output": pl.concat([index.select("Match_Score"), a, b.rename(names)], how="horizontal"), "unmatched": rest}
