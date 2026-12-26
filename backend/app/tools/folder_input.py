import datetime as dt
import fnmatch
import os
from typing import Any, Dict, List

import polars as pl

from app.paths import resolve_input
from app.tools.base import BaseNode, ConfigurationError

SCHEMA = {"FilePath": pl.String, "FileName": pl.String, "Extension": pl.String, "Size": pl.Int64, "Modified": pl.Datetime("us")}


def _patterns(raw: str, loose: bool) -> List[str]:
    """'csv', '.csv' and '*.csv' all mean the same thing."""
    out = []
    for part in (p.strip() for p in raw.split(",")):
        if not part or part == "*.*":
            continue
        if "*" in part or "?" in part:
            out.append(part)
        elif part.startswith("."):
            out.append(f"*{part}")
        else:
            out.append(f"*{part}*" if loose else f"*.{part}")
    return [p.lower() for p in out]


class FolderInputNode(BaseNode):
    MANIFEST = {
        "id": "folderInput",
        "name": "Folder Input",
        "category": "inout",
        "icon": "FolderOpen",
        "description": "List the files in a folder. Connect it to Dynamic Input to read them all.",
        "inputs": [],
        "ui_schema": [
            {"field": "folderPath", "type": "string", "label": "Folder Path", "default": "", "placeholder": "Leave empty for the uploads folder"},
            {"field": "extensions", "type": "string", "label": "File Pattern", "default": "*", "help": "Separate several with commas, such as *.csv, *.xlsx"},
            {"field": "excludePattern", "type": "string", "label": "Exclude", "default": "", "placeholder": "e.g. *draft*, *.tmp"},
            {"field": "recursive", "type": "boolean", "label": "Include subfolders", "default": False},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        folder = resolve_input(self.text("folderPath") or ".")
        if not os.path.isdir(folder):
            raise ConfigurationError(f"Folder not found: {self.text('folderPath')}")
        include, exclude = _patterns(self.text("extensions", "*"), False), _patterns(self.text("excludePattern"), True)

        rows = []
        for root, folders, files in os.walk(folder):
            self.check_cancelled()
            folders[:] = sorted(folders) if self.flag("recursive") else []
            for name in sorted(files):
                low = name.lower()
                if include and not any(fnmatch.fnmatch(low, p) for p in include):
                    continue
                if any(fnmatch.fnmatch(low, p) for p in exclude):
                    continue
                path = os.path.join(root, name)
                try:
                    info = os.stat(path)
                except OSError:
                    continue
                rows.append((path, name, os.path.splitext(low)[1], info.st_size, dt.datetime.fromtimestamp(info.st_mtime)))
        self.log(f"Found {len(rows)} files in {folder}")
        return pl.DataFrame(rows, schema=SCHEMA, orient="row")
