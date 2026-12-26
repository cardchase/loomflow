import glob
import os
import tempfile
from typing import Any, Dict

import polars as pl

from app.paths import is_wildcard, resolve_input
from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import cast_expr, parse_type
from app.utils.readers import FORMATS, concat_aligned, detect_format, normalise_format, read_file


class FileInputNode(BaseNode):
    """Reads files through app/utils/readers.py. Add a new format there and every input tool gets it."""

    MANIFEST = {
        "id": "fileInput",
        "name": "File Input",
        "category": "inout",
        "icon": "FileText",
        "description": "Read CSV, Excel, Parquet, JSON, XML, PDF, Word or text files. A wildcard such as sales_*.csv reads several at once.",
        "inputs": [],
        "ui_schema": [
            {"field": "filePath", "type": "file", "label": "File", "default": "", "placeholder": "Upload a file, or type a path, a wildcard or a web address"},
            {"field": "fileType", "type": "select", "label": "File Type", "options": ["auto"] + FORMATS, "default": "auto"},
            {"field": "excelSheet", "type": "excel_sheet", "label": "Sheet", "default": "", "show_if": {"@format": ["excel"]},
             "help": "Use * to read every sheet."},
            {"field": "csvDelimiter", "type": "select", "label": "Delimiter", "default": "auto", "show_if": {"@format": ["csv"]},
             "options": [{"label": "Detect automatically", "value": "auto"}, {"label": "Comma ,", "value": ","}, {"label": "Tab", "value": "\\t"},
                         {"label": "Semicolon ;", "value": ";"}, {"label": "Pipe |", "value": "|"}]},
            {"field": "csvEncoding", "type": "select", "label": "Text Encoding", "default": "auto", "show_if": {"@format": ["csv", "text"]},
             "options": [{"label": "Detect automatically", "value": "auto"}, {"label": "UTF-8", "value": "utf-8"},
                         {"label": "Windows-1252 (Western)", "value": "cp1252"}, {"label": "Latin-1", "value": "latin-1"}, {"label": "UTF-16", "value": "utf-16"}]},
            {"field": "csvHeader", "type": "boolean", "label": "First row holds column names", "default": True, "show_if": {"@format": ["csv", "excel"]}},
            {"field": "csvSkipRows", "type": "number", "label": "Rows to skip at the top", "default": 0, "min": 0, "show_if": {"@format": ["csv", "excel"]}},
            {"field": "pdfExtractionMode", "type": "select", "label": "Read From PDF", "default": "tables", "show_if": {"@format": ["pdf"]},
             "options": [{"label": "Tables", "value": "tables"}, {"label": "Text, line by line", "value": "text"}]},
            {"field": "process_local", "type": "boolean", "label": "Read the file here (off: pass its path on to Gemini AI)", "default": True,
             "show_if": {"@format": ["pdf"]}},
            {"field": "includeSourceFile", "type": "boolean", "label": "Add a column with the file name", "default": False},
            {"field": "schemaOverrides", "type": "schema_overrides", "label": "Column Types", "default": {}},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        raw = self.text("filePath")
        if not raw:
            raise ConfigurationError("Choose a file to read.")
        if raw.lower().startswith(("http://", "https://")):
            with tempfile.TemporaryDirectory() as folder:
                return self._read([self._download(raw, folder)])
        path = resolve_input(raw)
        if is_wildcard(path) and not os.path.exists(path):
            files = sorted(f for f in glob.glob(path, recursive=True) if os.path.isfile(f))
            if not files:
                raise FileNotFoundError(f"No files match {raw}")
        elif os.path.isfile(path):
            files = [path]
        else:
            raise FileNotFoundError(f"File not found: {raw}")
        return self._read(files)

    def _download(self, url: str, folder: str) -> str:
        from app.utils.http import download
        self.log(f"Downloading {url.split('?')[0]}")
        return download(url, folder, self.check_cancelled)

    def _read(self, files: list) -> pl.DataFrame:
        frames, semantic = [], {}
        for path in files:
            self.check_cancelled()
            fmt = normalise_format(self.param("fileType", "auto"))
            if fmt == "auto":
                fmt = detect_format(path)
            if not self.flag("process_local", True) and fmt in ("pdf", "image"):
                fmt = "image"  # The path travels on and Gemini AI uploads the file itself.
            try:
                df, meta = read_file(path, fmt, self.parameters, self.log)
            except Exception as exc:
                raise RuntimeError(f"Could not read {os.path.basename(path)}: {exc}") from exc
            semantic.update(meta)
            # Files saved before this setting existed always had the column.
            if self.flag("includeSourceFile", True):
                df = df.with_columns(pl.lit(os.path.basename(path)).alias("Source_File"))
            self.log(f"Read {os.path.basename(path)} as {fmt}: {df.height:,} rows, {df.width} columns.")
            frames.append(df)
        df = concat_aligned(frames, self.log)

        overrides = self.param("schemaOverrides", {}) or {}
        casts = []
        for col, name in overrides.items():
            target = parse_type(name)
            if col in df.columns and target is not None and df.schema[col] != target:
                casts.append(cast_expr(pl.col(col), df.schema[col], target, name).alias(col))
            if "currency" in str(name).lower():
                semantic[col] = semantic.get(col, "currency_usd")
            elif "percent" in str(name).lower():
                semantic[col] = "percentage"
            elif target is not None:
                semantic.pop(col, None)
        if casts:
            before = df
            df = df.with_columns(casts)
            for col in overrides:
                if col in df.columns:
                    lost = df[col].null_count() - before[col].null_count()
                    if lost > 0:
                        self.log(f"Warning: {lost:,} values in '{col}' could not be read as {overrides[col]} and are now empty.")
        self._semantic_metadata = {c: t for c, t in semantic.items() if c in df.columns}
        return df
