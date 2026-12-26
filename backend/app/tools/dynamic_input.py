import os
from typing import Any, Dict

import polars as pl

from app.paths import resolve_input
from app.tools.base import BaseNode, ConfigurationError
from app.utils.readers import concat_aligned, read_file

UNION, INTERSECT = "Union (Auto-Coerce to String)", "Intersect (Drop missing)"
STRICT, FAIL = "Strict (Align to Reference)", "Error on Type Mismatch"


class DynamicInputNode(BaseNode):
    MANIFEST = {
        "id": "dynamicInput",
        "name": "Dynamic Input",
        "category": "inout",
        "icon": "FileStack",
        "description": "Read every file listed in a column and stack them into one table.",
        "ui_schema": [
            {"field": "filePathColumn", "type": "column_select", "label": "Column With File Paths", "default": "FilePath"},
            {"field": "fileType", "type": "select", "label": "File Type",
             "options": ["Auto-detect", "CSV", "Excel", "JSON", "JSONL", "Parquet", "Text"], "default": "Auto-detect"},
            {"field": "onSchemaMismatch", "type": "select", "label": "If Columns Differ Between Files", "default": UNION,
             "options": [{"label": "Keep every column", "value": UNION}, {"label": "Keep only shared columns", "value": INTERSECT},
                         {"label": "Match the reference file", "value": STRICT}, {"label": "Stop with an error", "value": FAIL}]},
            {"field": "referenceFilePath", "type": "string", "label": "Reference File", "default": "", "show_if": {"onSchemaMismatch": [STRICT]},
             "help": "Leave empty to use the first file."},
            {"field": "skipErrors", "type": "boolean", "label": "Skip files that can't be read", "default": False},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        source = self.input_frame(inputs)
        column = self.text("filePathColumn", "FilePath")
        if column not in source.columns:
            candidates = [c for c, t in source.schema.items() if t == pl.String and "path" in c.lower()]
            if len(candidates) != 1:
                self.require_columns(source, [column], "file path column")
            column = candidates[0]
        paths = [p for p in source[column].cast(pl.String).to_list() if p and p.strip()]
        if not paths:
            self.log("There are no file paths to read.")
            return pl.DataFrame()
        mode = {"Union (Fill Nulls)": UNION}.get(self.text("onSchemaMismatch", UNION), self.text("onSchemaMismatch", UNION))

        frames, problems = [], []
        for raw in paths:
            self.check_cancelled()
            path = resolve_input(raw)
            try:
                if not os.path.isfile(path):
                    raise FileNotFoundError("file not found")
                df, meta = read_file(path, self.text("fileType", "auto"), self.parameters, self.log)
                self._semantic_metadata.update(meta)
                frames.append((os.path.basename(path), df))
            except Exception as exc:
                problems.append(f"{os.path.basename(raw)}: {exc}")
        # Older workflows skipped bad files without a word. Now it is a choice.
        if problems and not self.flag("skipErrors"):
            raise RuntimeError(f"Could not read {len(problems)} of {len(paths)} files. " + "; ".join(problems[:5]))
        for problem in problems:
            self.log(f"Skipped {problem}")
        if not frames:
            raise RuntimeError("None of the files could be read.")

        reference = frames[0][1]
        if mode == STRICT and self.text("referenceFilePath"):
            path = resolve_input(self.text("referenceFilePath"))
            if not os.path.isfile(path):
                raise ConfigurationError(f"Reference file not found: {self.text('referenceFilePath')}")
            reference = read_file(path, "auto", self.parameters, self.log)[0]
        for name, df in frames:
            missing = [c for c in reference.columns if c not in df.columns]
            extra = [c for c in df.columns if c not in reference.columns]
            types = [c for c in reference.columns if c in df.columns and df.schema[c] != reference.schema[c]]
            if (missing or extra or types) and mode == FAIL:
                raise RuntimeError(f"{name} does not match the first file. Missing: {missing or 'none'}. Extra: {extra or 'none'}. Different type: {types or 'none'}.")
            if missing or extra:
                self.log(f"{name} differs. Missing: {missing or 'none'}. Extra: {extra or 'none'}.")

        tagged = [df.with_columns(pl.lit(name).alias("SourceFile")) for name, df in frames]
        if mode == INTERSECT:
            shared = [c for c in tagged[0].columns if all(c in df.columns for df in tagged)]
            tagged = [df.select(shared) for df in tagged]
        elif mode == STRICT:
            keep = [c for c in reference.columns if c != "SourceFile"] + ["SourceFile"]
            tagged = [df.with_columns([pl.lit(None, dtype=pl.Null).alias(c) for c in keep if c not in df.columns]).select(keep)
                      for df in tagged]
        result = concat_aligned(tagged, self.log)
        self.log(f"Combined {len(frames)} files into {result.height:,} rows.")
        return result
