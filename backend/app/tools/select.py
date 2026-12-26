from typing import Any, Dict

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, parse_type


class SelectNode(BaseNode):
    MANIFEST = {
        "id": "select",
        "name": "Select",
        "category": "prep",
        "icon": "Columns",
        "description": "Pick, reorder and rename columns, and change their types.",
        "ui_schema": [
            {"field": "columns", "type": "select_rename_table", "label": "Columns", "default": []},
            {"field": "keepUnknown", "type": "boolean", "label": "Also keep new columns that appear later", "default": True},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        config = self.param("columns", []) or []
        if not config:
            return df
        config = sorted(config, key=lambda c: c.get("order_index") if isinstance(c.get("order_index"), (int, float)) else 1e9)
        exprs, used, semantic, checks = [], {}, {}, []
        for item in config:
            name = item.get("name")
            if not name or item.get("keep", True) is False:
                continue
            if name not in df.columns:
                self.log(f"Warning: '{name}' is no longer in the incoming data, so it was left out.")
                continue
            new_name = str(item.get("rename") or "").strip() or name
            if new_name in used:
                raise ConfigurationError(f"Two columns would be called '{new_name}' ({used[new_name]} and {name}). Rename one of them.")
            used[new_name] = name
            type_name = item.get("type") or ""
            target = parse_type(type_name)
            exprs.append(cast_expr(pl.col(name), df.schema[name], target, type_name).alias(new_name))
            if target is not None and target != df.schema[name]:
                checks.append((name, new_name, type_name))
            if "currency" in str(type_name).lower():
                semantic[new_name] = self.upstream_semantic_metadata.get(name, "currency_usd")
            elif "percent" in str(type_name).lower():
                semantic[new_name] = "percentage"
            elif name in self.upstream_semantic_metadata:
                semantic[new_name] = self.upstream_semantic_metadata[name]
        if self.flag("keepUnknown", False):
            known = {c.get("name") for c in config}
            for name in df.columns:
                if name not in known and name not in used:
                    exprs.append(pl.col(name))
                    self.log(f"Kept the new column '{name}'.")
        if not exprs:
            raise ConfigurationError("Every column is switched off. Keep at least one.")
        result = df.select(exprs)
        for name, new_name, type_name in checks:
            lost = result[new_name].null_count() - df[name].null_count()
            if lost > 0:
                self.log(f"Warning: {lost:,} values in '{name}' could not be read as {type_name} and are now empty.")
        self._semantic_metadata = semantic
        return result
