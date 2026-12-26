"""Write a DataFrame to any supported file format. Every output tool goes through here."""
import html
import os
import re
from typing import Any, Callable, Dict

import polars as pl

from app.utils.dtypes import cast_expr, flatten_nested

HTML_COLUMN = "__loomflow_html_payload__"
EXTENSION_FOR = {"csv": ".csv", "excel": ".xlsx", "parquet": ".parquet", "json": ".json",
                 "jsonl": ".jsonl", "avro": ".avro", "arrow": ".arrow", "html": ".html"}
KNOWN_EXTENSIONS = {".csv": "csv", ".tsv": "csv", ".txt": "csv", ".xlsx": "excel", ".parquet": "parquet",
                    ".json": "json", ".jsonl": "jsonl", ".ndjson": "jsonl", ".avro": "avro",
                    ".arrow": "arrow", ".feather": "arrow", ".html": "html", ".htm": "html"}
APPENDABLE = ("csv", "excel", "parquet", "json", "jsonl", "arrow", "avro")

Log = Callable[[str], None]


def match_extension(path: str, fmt: str) -> str:
    """Make the file name agree with the format: 'report' or 'report.csv' saved as excel becomes 'report.xlsx'."""
    base, ext = os.path.splitext(path)
    if ext.lower() in KNOWN_EXTENSIONS:
        return path if KNOWN_EXTENSIONS[ext.lower()] == fmt else base + EXTENSION_FOR[fmt]
    return path + EXTENSION_FOR[fmt]


def write_file(df: pl.DataFrame, path: str, fmt: str, mode: str = "overwrite", sheet: str = "Sheet1",
               log: Log = lambda m: None) -> None:
    """
    The file is written next to its destination and then moved into place, so a
    failure half way never leaves a damaged file behind.
    """
    if fmt not in EXTENSION_FOR:
        raise ValueError(f"Unsupported output format '{fmt}'. Supported formats: {', '.join(EXTENSION_FOR)}")
    if HTML_COLUMN in df.columns and fmt != "html":
        raise ValueError("The incoming data is a chart or report. Set the Output Format to html.")
    if os.path.isdir(path):
        raise ValueError(f"'{path}' is a folder. Add a file name.")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    append = mode == "append" and os.path.exists(path)
    if append and fmt not in APPENDABLE:
        raise ValueError(f"A {fmt} file can't be appended to. Use overwrite.")
    if append and fmt in ("parquet", "json", "avro", "arrow"):
        from app.utils.readers import concat_aligned, read_file
        existing, _ = read_file(path, fmt)
        df = concat_aligned([existing, df], log)
        append = False

    tmp = f"{path}.loomflow-tmp{os.path.splitext(path)[1]}"
    try:
        if fmt == "excel":
            _write_excel(df, path, tmp, sheet, mode, log)
        elif append and fmt == "csv":
            _append_csv(df, path, log)
            return
        elif append and fmt == "jsonl":
            _append_jsonl(df, path)
            return
        else:
            _WRITERS[fmt](df, tmp, path)
        os.replace(tmp, path)
    except PermissionError:
        raise ValueError(f"'{os.path.basename(path)}' can't be written. Close it if it is open in another program.")
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _separator(path: str) -> str:
    return "\t" if path.lower().endswith(".tsv") else ","


def _write_csv(df: pl.DataFrame, tmp: str, path: str) -> None:
    flatten_nested(df).write_csv(tmp, separator=_separator(path))


def _append_csv(df: pl.DataFrame, path: str, log: Log) -> None:
    from app.utils.readers import parse_delimited
    with open(path, "rb") as handle:
        first = handle.readline().decode("utf-8-sig", errors="replace")
        handle.seek(0, os.SEEK_END)
        needs_newline = handle.tell() > 0 and (handle.seek(-1, os.SEEK_END), handle.read(1))[1] != b"\n"
    sep = _separator(path)
    header = parse_delimited(first + first, {"csvDelimiter": sep, "inferTypes": False})[0].columns if first.strip() else []
    df = flatten_nested(df)
    if header:
        extra = [c for c in df.columns if c not in header]
        if extra:
            raise ValueError(f"Can't append: the existing file has no column for {', '.join(extra)}. Its columns are {', '.join(header)}.")
        missing = [c for c in header if c not in df.columns]
        if missing:
            log(f"The existing file also has {', '.join(missing)}. Those cells are left empty.")
        df = df.with_columns([pl.lit(None, dtype=pl.String).alias(c) for c in missing]).select(header)
    with open(path, "ab") as handle:
        if needs_newline:
            handle.write(b"\n")
        df.write_csv(handle, include_header=not header, separator=sep)


def _append_jsonl(df: pl.DataFrame, path: str) -> None:
    with open(path, "rb") as handle:
        handle.seek(0, os.SEEK_END)
        needs_newline = handle.tell() > 0 and (handle.seek(-1, os.SEEK_END), handle.read(1))[1] != b"\n"
    with open(path, "ab") as handle:
        if needs_newline:
            handle.write(b"\n")
        df.write_ndjson(handle)


def _write_excel(df: pl.DataFrame, path: str, tmp: str, sheet: str, mode: str, log: Log) -> None:
    sheet = re.sub(r"[\[\]:*?/\\]", "_", str(sheet or "Sheet1"))[:31] or "Sheet1"
    if df.height > 1_048_575:
        raise ValueError(f"Excel holds at most 1,048,575 rows and this data has {df.height:,}. Use CSV or Parquet.")
    df = flatten_nested(df)
    df = df.with_columns([pl.when(pl.col(c).is_finite()).then(pl.col(c)).alias(c)
                          for c, t in df.schema.items() if t.is_float()])
    # Excel rounds numbers beyond 15 digits, so long ids are stored as text.
    df = df.with_columns([cast_expr(pl.col(c), t, pl.String).alias(c) for c, t in df.schema.items()
                          if t.is_integer() and df.height and (df[c].max() or 0) >= 10 ** 15])

    if mode == "append" and os.path.exists(path):
        import shutil
        from openpyxl import load_workbook
        shutil.copyfile(path, tmp)
        book = load_workbook(tmp)
        if sheet in book.sheetnames:
            ws = book[sheet]
            header = [str(c.value) if c.value is not None else "" for c in ws[1]] if ws.max_row else []
            extra = [c for c in df.columns if c not in header]
            if any(header) and extra:
                raise ValueError(f"Can't append: sheet '{sheet}' has no column for {', '.join(extra)}.")
            if not any(header):
                header = df.columns
                ws.append(header)
        else:
            ws, header = book.create_sheet(sheet), df.columns
            ws.append(header)
        for row in df.iter_rows(named=True):
            ws.append([row.get(c) for c in header])
        book.save(tmp)
        log(f"Appended {df.height} rows to sheet '{sheet}'.")
        return
    df.write_excel(tmp, worksheet=sheet, autofit=df.height <= 50_000)


def _write_html(df: pl.DataFrame, tmp: str, path: str) -> None:
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.write(to_html(df, os.path.splitext(os.path.basename(path))[0]))


def to_html(df: pl.DataFrame, title: str = "Loomflow") -> str:
    """Charts and reports become a self-contained page. Plain data becomes a styled table."""
    if HTML_COLUMN in df.columns:
        parts = [p for p in df[HTML_COLUMN].to_list() if p]
        if not parts:
            raise ValueError("The chart or report upstream is empty. Finish configuring it first.")
        body = parts[0] if len(parts) == 1 else "\n<hr>\n".join(parts)
        body = _inline_plotly(body)
        if "<html" in body.lower():
            return body
        return f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title></head><body>{body}</body></html>"
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    rows = "".join("<tr>" + "".join(f"<td>{'' if v is None else html.escape(str(v))}</td>" for v in r) + "</tr>"
                   for r in df.iter_rows())
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title><style>"
            "body{font-family:Inter,system-ui,sans-serif;color:#1e293b;margin:2rem}table{border-collapse:collapse;font-size:14px}"
            "th{background:#f1f5f9;text-align:left}th,td{padding:.5rem .75rem;border-bottom:1px solid #e2e8f0}</style></head>"
            f"<body><h1>{html.escape(title)}</h1><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></body></html>")


def _inline_plotly(body: str) -> str:
    """Swap the plotly.js download for the library itself, so a saved chart opens offline."""
    pattern = r'<script[^>]+src="https://cdn\.plot\.ly/plotly[^"]*"[^>]*></script>'
    if not re.search(pattern, body):
        return body
    from plotly.offline import get_plotlyjs
    script = f"<script>{get_plotlyjs()}</script>"
    return re.sub(pattern, lambda m: script, body, count=1)


_WRITERS: Dict[str, Callable[[pl.DataFrame, str, str], Any]] = {
    "csv": _write_csv,
    "parquet": lambda df, tmp, path: df.write_parquet(tmp),
    "arrow": lambda df, tmp, path: df.write_ipc(tmp),
    "json": lambda df, tmp, path: df.write_json(tmp),
    "jsonl": lambda df, tmp, path: df.write_ndjson(tmp),
    "avro": lambda df, tmp, path: flatten_nested(df).write_avro(tmp),
    "html": _write_html,
}
