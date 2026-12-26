from typing import Any, Dict, List

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, common_type


class JoinNode(BaseNode):
    MANIFEST = {
        "id": "join",
        "name": "Join",
        "category": "join",
        "icon": "GitMerge",
        "description": "Match two tables on one or more columns. J holds the matches, L and R hold the rows without one.",
        "inputs": [{"id": "left", "label": "Left", "short": "L"}, {"id": "right", "label": "Right", "short": "R"}],
        "outputs": [{"id": "L", "label": "Left only", "short": "L"}, {"id": "J", "label": "Joined", "short": "J"},
                    {"id": "R", "label": "Right only", "short": "R"}],
        "ui_schema": [
            {"field": "how", "type": "select", "label": "Rows in the J Output", "default": "inner",
             "options": [{"label": "Matches only (inner)", "value": "inner"}, {"label": "Matches and all left rows", "value": "left"},
                         {"label": "Matches and all right rows", "value": "right"}, {"label": "Everything (full)", "value": "full"}]},
        ],
        "defaultParams": {"left_keys": [], "right_keys": [], "how": "inner"},
    }

    def _keys(self, side: str) -> List[str]:
        for name in (f"{side}_keys", f"{side}_key", f"{side}_on"):
            keys = self.columns(name)
            if keys:
                return keys
        return []

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        left, right = self.input_frame(inputs, "left"), self.input_frame(inputs, "right")
        left_keys, right_keys = self._keys("left"), self._keys("right")
        if not left_keys or not right_keys:
            raise ConfigurationError("Choose the columns to match on.")
        if len(left_keys) != len(right_keys):
            raise ConfigurationError("Each left column needs a right column to match.")
        self.require_columns(left, left_keys, "left column")
        self.require_columns(right, right_keys, "right column")

        # Keys are compared as one common type, so 42 in one file matches "42" in the other.
        names = [f"__key_{i}" for i in range(len(left_keys))]
        left_k, right_k = [], []
        for name, a, b in zip(names, left_keys, right_keys):
            ta, tb = left.schema[a], right.schema[b]
            target = common_type([ta, tb])
            if ta != tb:
                self.log(f"'{a}' is {ta} and '{b}' is {tb}, so they are compared as {target}.")
            left_k.append(cast_expr(pl.col(a), ta, target).alias(name))
            right_k.append(cast_expr(pl.col(b), tb, target).alias(name))
        left_work, right_work = left.with_columns(left_k), right.with_columns(right_k)

        # Same-named columns from the right get a suffix. Key pairs with one name are kept once.
        shared = {a for a, b in zip(left_keys, right_keys) if a == b}
        rename, taken = {}, set(left.columns)
        for col in right.columns:
            if col in shared:
                continue
            new = col
            while new in taken:
                new = f"{new}_right"
            taken.add(new)
            rename[col] = new
        how = self.text("how", "inner").lower()
        how = how if how in ("inner", "left", "right", "full") else "inner"
        right_named = right_work.select([pl.col(n) for n in names] + [pl.col(c).alias(n) for c, n in rename.items()])
        order = {"inner": "left_right", "left": "left_right", "right": "right_left", "full": "left_right"}[how]
        joined = left_work.join(right_named, on=names, how=how, coalesce=True, maintain_order=order)
        if how in ("right", "full") and shared:
            # Rows found only on the right have no left key, so take it from the match key.
            joined = joined.with_columns([
                pl.coalesce([pl.col(a), cast_expr(pl.col(n), joined.schema[n], left.schema[a])]).alias(a)
                for n, a in zip(names, left_keys) if a in shared])
        joined = joined.drop(names)
        result = {
            "L": left_work.join(right_work.select(names), on=names, how="anti", maintain_order="left").drop(names),
            "J": joined,
            "R": right_work.join(left_work.select(names), on=names, how="anti", maintain_order="left").drop(names),
        }
        if joined.height > max(left.height, right.height) and how == "inner":
            self.log("Some keys appear more than once on both sides, so the join gives more rows than either input.")
        return {"J": result["J"], "L": result["L"], "R": result["R"]}
