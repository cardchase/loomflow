"""Write a DataFrame to any supported file format. Every output tool goes through here."""
import html
import codecs
import csv
import io
import os
import re
import uuid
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

    # Its own name, so a scheduled run and an open workflow can't write to each other's file.
    tmp = f"{path}.{uuid.uuid4().hex[:8]}.loomflow-tmp{os.path.splitext(path)[1]}"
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


def _plain_binary(df: pl.DataFrame) -> pl.DataFrame:
    """JSON has no type for raw bytes."""
    return df.with_columns([pl.col(c).bin.encode("base64") for c, t in df.schema.items() if t == pl.Binary])


def _for_avro(df: pl.DataFrame) -> pl.DataFrame:
    """Avro files only know a few types."""
    casts = []
    for c, t in flatten_nested(df).schema.items():
        if t.is_integer() and t not in (pl.Int32, pl.Int64):
            casts.append(pl.col(c).cast(pl.Int64))
        elif isinstance(t, pl.Datetime) and t.time_zone:
            casts.append(pl.col(c).dt.convert_time_zone("UTC").dt.replace_time_zone(None))
        elif t in (pl.Time, pl.Null) or isinstance(t, (pl.Categorical, pl.Enum)):
            casts.append(pl.col(c).cast(pl.String))
    return flatten_nested(df).with_columns(casts)


def _encoding_of(path: str) -> str:
    """The encoding to add to an existing file with, without a byte order mark."""
    with open(path, "rb") as handle:
        start = handle.read(2)
        if start in (b"\xff\xfe", b"\xfe\xff"):
            return "utf-16-le" if start == b"\xff\xfe" else "utf-16-be"
        handle.seek(0)
        decoder = codecs.getincrementaldecoder("utf-8")()
        try:
            while block := handle.read(1 << 20):
                decoder.decode(block)
            decoder.decode(b"", True)
            return "utf-8"
        except UnicodeDecodeError:
            return "cp1252"


def _append_bytes(path: str, new: bytes, line_end: bytes) -> None:
    """Adds to a file. If that fails half way, for example on a full disk, the file is cut back to what it was."""
    with open(path, "r+b") as handle:
        size = handle.seek(0, os.SEEK_END)
        if size:
            handle.seek(max(0, size - len(line_end)))
            if handle.read() != line_end:
                new = line_end + new
        try:
            handle.write(new)
            handle.flush()
        except BaseException:
            handle.truncate(size)
            raise


def _append_csv(df: pl.DataFrame, path: str, log: Log) -> None:
    from app.utils.readers import _unique_names, sniff_delimiter
    encoding = _encoding_of(path)
    with open(path, encoding=encoding, errors="replace", newline="") as handle:
        sample = handle.read(200_000).lstrip("\ufeff\r\n")
    # New rows follow the separator and the encoding the file already has.
    first = lambda s: next(csv.reader(io.StringIO(sample, newline=""), delimiter=s), [])
    sep = _separator(path)
    if len(first(sep)) < 2 and len(first(sniff_delimiter(sample))) >= 2:
        sep = sniff_delimiter(sample)
        log(f"The existing file is separated by {sep!r}, so the new rows are too.")
    header = _unique_names(first(sep)) if sample.strip() else []
    df = flatten_nested(df)
    if header and len({c.strip() for c in df.columns}) == df.width:
        df = df.rename({c: c.strip() for c in df.columns})
    if header:
        extra = [c for c in df.columns if c not in header]
        if extra:
            raise ValueError(f"Can't append: the existing file has no column for {', '.join(extra)}. Its columns are {', '.join(header)}.")
        missing = [c for c in header if c not in df.columns]
        if missing:
            log(f"The existing file also has {', '.join(missing)}. Those cells are left empty.")
        df = df.with_columns([pl.lit(None, dtype=pl.String).alias(c) for c in missing]).select(header)
    text = df.write_csv(include_header=not header, separator=sep)
    try:
        _append_bytes(path, text.encode(encoding), "\n".encode(encoding))
    except UnicodeEncodeError as exc:
        raise ValueError(f"Can't append: the existing file uses the older Windows-1252 encoding, which has no '{exc.object[exc.start]}'. "
                         "Replace the file instead, so it is saved as UTF-8.")


def _append_jsonl(df: pl.DataFrame, path: str) -> None:
    buffer = io.BytesIO()
    _plain_binary(df).write_ndjson(buffer)
    _append_bytes(path, buffer.getvalue(), b"\n")


def _fit_excel(df: pl.DataFrame, log: Log) -> pl.DataFrame:
    """Excel has no time zones, no dates before 1900 and at most 32,767 characters in a cell."""
    casts = []
    for c, t in df.schema.items():
        e = pl.col(c)
        if isinstance(t, pl.Datetime) and t.time_zone:
            e = e.dt.replace_time_zone(None)
            log(f"Excel has no time zones, so '{c}' holds the local time in {t.time_zone}.")
        if (t == pl.Date or isinstance(t, pl.Datetime)) and df[c].null_count() < df.height and df[c].dt.year().min() < 1900:
            e = cast_expr(e, pl.Date if t == pl.Date else pl.Datetime("us"), pl.String)
            log(f"Excel has no dates before 1900, so '{c}' is saved as text.")
        if t == pl.String:
            if (df[c].str.len_chars().max() or 0) > 32_767:
                log(f"Warning: an Excel cell holds at most 32,767 characters, so longer text in '{c}' was cut off. Use CSV or Parquet to keep all of it.")
            e = e.str.replace_all(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "").str.head(32_767)
        casts.append(e.alias(c))
    return df.with_columns(casts)


def _write_excel(df: pl.DataFrame, path: str, tmp: str, sheet: str, mode: str, log: Log) -> None:
    sheet = re.sub(r"[\[\]:*?/\\]", "_", str(sheet or "Sheet1"))[:31] or "Sheet1"
    if df.height > 1_048_575:
        raise ValueError(f"Excel holds at most 1,048,575 rows and this data has {df.height:,}. Use CSV or Parquet.")
    lengths = {c: pl.col(c) for c, t in df.schema.items() if isinstance(t, pl.Duration)}
    df = flatten_nested(df.with_columns([(e.dt.total_microseconds() / 86_400_000_000).alias(c) for c, e in lengths.items()]))  # Excel counts in days.
    df = _fit_excel(df, log)
    df = df.with_columns([pl.when(pl.col(c).is_finite()).then(pl.col(c)).alias(c)
                          for c, t in df.schema.items() if t.is_float()])
    # Excel rounds numbers beyond 15 digits, so long ids are stored as text.
    df = df.with_columns([cast_expr(pl.col(c), t, pl.String).alias(c) for c, t in df.schema.items()
                          if t.is_integer() and df.height and max(abs(df[c].max() or 0), abs(df[c].min() or 0)) >= 10 ** 15])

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
            for cell in ws[ws.max_row] if any(isinstance(v, str) and v[:1] in ("=", "#") for v in row.values()) else ():
                if isinstance(cell.value, str):
                    cell.data_type = "s"  # Text that starts with = is still text. It must never run as a formula.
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
    "json": lambda df, tmp, path: _plain_binary(df).write_json(tmp),
    "jsonl": lambda df, tmp, path: _plain_binary(df).write_ndjson(tmp),
    "avro": lambda df, tmp, path: _for_avro(df).write_avro(tmp),
    "html": _write_html,
}
