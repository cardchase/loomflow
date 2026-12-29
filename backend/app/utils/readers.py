"""Read any supported file format into a DataFrame. Every input tool goes through here."""
import csv
import io
import json
import os
from typing import Any, Callable, Dict, List, Optional

import polars as pl

from app.utils.semantic_profiler import infer_types

EXTENSIONS = {
    ".csv": "csv", ".tsv": "csv", ".tab": "csv", ".psv": "csv", ".dat": "csv",
    ".xlsx": "excel", ".xls": "excel", ".xlsm": "excel", ".xlsb": "excel", ".ods": "excel",
    ".parquet": "parquet", ".pq": "parquet",
    ".arrow": "arrow", ".feather": "arrow", ".ipc": "arrow",
    ".json": "json", ".geojson": "json",
    ".jsonl": "jsonl", ".ndjson": "jsonl",
    ".avro": "avro", ".xml": "xml",
    ".pdf": "pdf", ".txt": "text", ".log": "text", ".md": "text",
    ".docx": "word", ".doc": "word",
    ".jpg": "image", ".jpeg": "image", ".png": "image", ".gif": "image",
    ".webp": "image", ".bmp": "image", ".tif": "image", ".tiff": "image",
}
FORMATS = ["csv", "excel", "parquet", "json", "jsonl", "arrow", "avro", "xml", "pdf", "text", "word"]
COMPRESSED = (".gz", ".zst", ".bz2", ".xz")

DELIMITERS = {"\\t": "\t", "tab": "\t", "comma": ",", "semicolon": ";", "pipe": "|", "space": " "}
ENCODINGS = {"utf8": "utf-8", "utf-8": "utf-8", "utf-8-sig": "utf-8", "latin1": "latin-1", "latin-1": "latin-1",
             "iso-8859-1": "latin-1", "windows-1252": "cp1252", "cp1252": "cp1252", "ascii": "ascii",
             "utf-16": "utf-16", "utf16": "utf-16"}

Log = Callable[[str], None]


def detect_format(path: str) -> str:
    """Pick a format from the file name. 'sales.csv.gz' counts as csv."""
    base = path.lower()
    for ext in COMPRESSED:
        if base.endswith(ext):
            base = base[: -len(ext)]
    ext = os.path.splitext(base)[1]
    if ext not in EXTENSIONS:
        raise ValueError(f"Can't tell the format of '{os.path.basename(path)}' from its name. Pick a File Type.")
    return EXTENSIONS[ext]


def normalise_format(name: Any) -> str:
    text = str(name or "auto").strip().lower()
    return {"auto-detect": "auto", "": "auto", "xlsx": "excel", "xls": "excel", "txt": "text",
            "ndjson": "jsonl", "docx": "word", "feather": "arrow", "ipc": "arrow"}.get(text, text)


def read_file(path: str, fmt: str = "auto", options: Optional[Dict[str, Any]] = None, log: Log = lambda m: None
              ) -> tuple:
    """Returns (DataFrame, semantic types)."""
    options = options or {}
    fmt = normalise_format(fmt)
    if fmt == "auto":
        fmt = detect_format(path)
    reader = READERS.get(fmt)
    if reader is None:
        raise ValueError(f"Unsupported file type '{fmt}'. Supported types: {', '.join(FORMATS)}")
    result = reader(path, options, log)
    df, meta = result if isinstance(result, tuple) else (result, {})
    return df, meta


# --------------------------------------------------------------------------- text helpers

def _open_bytes(path: str) -> bytes:
    low = path.lower()
    if low.endswith(".gz"):
        import gzip
        opener = gzip.open
    elif low.endswith(".bz2"):
        import bz2
        opener = bz2.open
    elif low.endswith(".xz"):
        import lzma
        opener = lzma.open
    elif low.endswith(".zst"):
        raise ValueError("Zstandard text files are not supported. Use gzip, or a Parquet file.")
    else:
        opener = open
    with opener(path, "rb") as handle:
        return handle.read()


def decode_text(raw: bytes, encoding: Any = "auto", log: Log = lambda m: None) -> str:
    name = str(encoding or "auto").strip().lower()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    if name in ("auto", "utf-8", "utf8", "utf-8-sig"):
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            log("The file is not valid UTF-8, so it was read as Windows-1252.")
            return raw.decode("cp1252", errors="replace")
    try:
        return raw.decode(ENCODINGS.get(name, name))
    except LookupError:
        raise ValueError(f"Unknown text encoding '{encoding}'.")


def _lines(text: str) -> List[str]:
    """Lines end where the file says so. splitlines() also breaks on rare characters that can be inside a value."""
    return text.replace("\r\n", "\n").split("\n") if "\n" in text else text.split("\r")


def sniff_delimiter(sample: str) -> str:
    """The separator that gives the most columns consistently across the first lines."""
    lines = [line for line in sample.splitlines()[:30] if line.strip()]
    best, best_score = ",", 0.0
    for sep in [",", "\t", ";", "|"]:
        try:
            widths = [len(row) for row in csv.reader(lines, delimiter=sep)]
        except csv.Error:
            continue
        if not widths or widths[0] < 2:
            continue
        score = widths[0] * (sum(w == widths[0] for w in widths) / len(widths)) ** 2
        if score > best_score:
            best, best_score = sep, score
    return best


def _unique_names(names: List[Any]) -> List[str]:
    """Blank headers become Column_3, and repeats get a suffix, so no column is lost."""
    out, used = [], set()
    for i, raw in enumerate(names, 1):
        base = str(raw).strip() if raw is not None and str(raw).strip() else f"Column_{i}"
        name, n = base, 2
        while name in used:
            name, n = f"{base}_{n}", n + 1
        used.add(name)
        out.append(name)
    return out


def frame_from_rows(rows: List[list], header: bool = True) -> pl.DataFrame:
    """Build a text DataFrame from ragged rows."""
    rows = [list(r) for r in rows]
    if not rows:
        return pl.DataFrame()
    width = max(len(r) for r in rows)
    names = _unique_names((rows[0] + [None] * width)[:width]) if header else [f"Field_{i + 1}" for i in range(width)]
    body = rows[1:] if header else rows
    data = {n: [None if i >= len(r) or r[i] is None else str(r[i]) for r in body] for i, n in enumerate(names)}
    return pl.DataFrame(data, schema={n: pl.String for n in names})


def _resolve_delimiter(raw: Any) -> Optional[str]:
    text = "" if raw is None else str(raw)
    if text.strip().lower() in ("", "auto") and text not in (" ", "\t"):
        return None
    sep = DELIMITERS.get(text.strip().lower(), text)
    if len(sep) != 1:
        raise ValueError(f"The delimiter must be a single character, not '{text}'.")
    return sep


def parse_delimited(text: str, options: Dict[str, Any], log: Log = lambda m: None) -> tuple:
    """Parse CSV-like text. Returns (DataFrame, semantic types)."""
    header = options.get("csvHeader", True) is not False
    skip = int(options.get("csvSkipRows") or 0)
    if skip:
        text = "\n".join(_lines(text)[skip:])
    text = text.lstrip("\r\n")
    if not text.strip():
        log("The file is empty.")
        return pl.DataFrame(), {}

    sep = _resolve_delimiter(options.get("csvDelimiter"))
    sniffed = sniff_delimiter(text[:200_000])
    if sep is None:
        sep = sniffed
    elif sniffed != sep and len(next(csv.reader([text.split("\n", 1)[0]], delimiter=sep), [])) < 2:
        if len(next(csv.reader([text.split("\n", 1)[0]], delimiter=sniffed), [])) >= 2:
            log(f"Splitting on {sep!r} gave one column, so {sniffed!r} was used instead.")
            sep = sniffed

    try:
        # Everything is read as text first. Types are then inferred from all rows, so
        # an odd value on row 500,000 can't break the read and 00123 keeps its zeros.
        raw = pl.read_csv(io.BytesIO(text.encode("utf-8")), separator=sep, has_header=False,
                          infer_schema=False)
        rows_ok = raw.height > 0
    except Exception as exc:
        rows_ok = False
        log(f"Some rows have an unexpected number of columns ({str(exc).splitlines()[0]}). Padding them instead.")
    if rows_ok:
        if header:
            names = _unique_names(raw.row(0))
            df = raw.slice(1)
        else:
            names = [f"Field_{i + 1}" for i in range(raw.width)]
            df = raw
        df.columns = names
    else:
        df = frame_from_rows([r for r in csv.reader(io.StringIO(text), delimiter=sep) if r], header)
        df = df.with_columns(pl.when(pl.col(pl.String) == "").then(None).otherwise(pl.col(pl.String)).name.keep())

    if options.get("inferTypes", True) is False:
        return df, {}
    df, meta, notes = infer_types(df)
    for note in notes:
        log(note)
    return df, meta


# --------------------------------------------------------------------------- one reader per format

def _read_csv(path: str, options: Dict[str, Any], log: Log) -> tuple:
    return parse_delimited(decode_text(_open_bytes(path), options.get("csvEncoding"), log), options, log)


def _read_excel(path: str, options: Dict[str, Any], log: Log) -> tuple:
    import fastexcel
    book = fastexcel.read_excel(path)
    names = book.sheet_names
    wanted = str(options.get("excelSheet") or "").strip()
    if not wanted:
        chosen = names[:1]
    elif wanted == "*":
        chosen = names
    elif wanted in names:
        chosen = [wanted]
    elif wanted.isdigit() and 1 <= int(wanted) <= len(names):
        chosen = [names[int(wanted) - 1]]
    else:
        raise ValueError(f"There is no sheet called '{wanted}'. Sheets in this file: {', '.join(names)}")

    header = options.get("csvHeader", True) is not False
    skip = int(options.get("csvSkipRows") or 0)
    frames, meta = [], {}
    for sheet in chosen:
        loaded = book.load_sheet(sheet, header_row=0 if header else None, skip_rows=skip or None)
        df = loaded.to_polars()
        df = df.rename({c: c.replace("__UNNAMED__", "Column_") if header else f"Field_{i + 1}"
                        for i, c in enumerate(df.columns)})
        # Formatting often leaves blank rows below the data.
        if df.width:
            df = df.filter(~pl.all_horizontal(pl.all().is_null()))
        df = df.with_columns([pl.col(c).cast(pl.Datetime("us")) for c, t in df.schema.items() if isinstance(t, pl.Datetime)])
        df = df.with_columns([pl.col(c).cast(pl.String) for c, t in df.schema.items() if t == pl.Null])
        df = _whole_floats_to_int(df)
        df, sheet_meta, notes = infer_types(df)
        meta.update(sheet_meta)
        for note in notes:
            log(note)
        if len(chosen) > 1:
            df = df.with_columns(pl.lit(sheet).alias("Sheet_Name"))
        frames.append(df)
    return concat_aligned(frames, log), meta


def _whole_floats_to_int(df: pl.DataFrame) -> pl.DataFrame:
    """Excel stores every number as a float, so 42 arrives as 42.0."""
    casts = []
    for col, dtype in df.schema.items():
        if dtype == pl.Float64:
            s = df[col].drop_nulls()
            if s.len() and bool((s.is_finite() & (s == s.floor()) & (s.abs() < 2 ** 53)).all()):
                casts.append(pl.col(col).cast(pl.Int64))
    return df.with_columns(casts) if casts else df


def concat_aligned(frames: List[pl.DataFrame], log: Log = lambda m: None) -> pl.DataFrame:
    """Stack frames by column name, filling gaps with null and widening types that differ."""
    from app.utils.dtypes import align_frames
    frames = [f for f in frames if f.width]
    if not frames:
        return pl.DataFrame()
    if len(frames) == 1:
        return frames[0]
    frames, changed = align_frames(frames)
    if changed:
        log(f"These columns had different types across inputs and were widened to match: {', '.join(changed)}")
    return pl.concat(frames, how="diagonal_relaxed")


def _read_parquet(path: str, options: Dict[str, Any], log: Log) -> pl.DataFrame:
    return pl.read_parquet(path, glob=False)


def _read_arrow(path: str, options: Dict[str, Any], log: Log) -> pl.DataFrame:
    try:
        return pl.read_ipc(path)
    except Exception:
        return pl.read_ipc_stream(path)


def _read_avro(path: str, options: Dict[str, Any], log: Log) -> pl.DataFrame:
    return pl.read_avro(path)


def frame_from_json(data: Any) -> pl.DataFrame:
    """Accepts a list of records, one record, a list of plain values, or an API reply that wraps a list."""
    if isinstance(data, dict):
        lists = [v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict)]
        if len(lists) == 1:
            data = lists[0]
        elif data and all(isinstance(v, list) for v in data.values()) and len({len(v) for v in data.values()}) == 1:
            return pl.DataFrame(data, strict=False)
        else:
            data = [data]
    if not isinstance(data, list):
        data = [data]
    if not data:
        return pl.DataFrame()
    if not all(isinstance(r, dict) for r in data):
        data = [r if isinstance(r, dict) else {"value": r} for r in data]

    columns: Dict[str, None] = {}
    for record in data:
        for key in record:
            columns.setdefault(str(key))
    series = []
    for col in columns:
        values = [r.get(col) for r in data]
        kinds = {type(v) for v in values if v is not None}
        if len(kinds) > 1 and not kinds <= {int, float}:
            values = [None if v is None else v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in values]
        try:
            series.append(pl.Series(col, values, strict=False))
        except Exception:
            series.append(pl.Series(col, [None if v is None else json.dumps(v, ensure_ascii=False) for v in values]))
    return pl.DataFrame(series)


def parse_iso_dates(df: pl.DataFrame) -> pl.DataFrame:
    """JSON has no date type, so dates arrive as text."""
    picks = [c for c, t in df.schema.items() if t == pl.String
             and bool(df[c].drop_nulls().head(50).str.contains(r"^\d{4}-\d{2}-\d{2}").all()) and df[c].null_count() < df.height]
    if not picks:
        return df
    typed, _, _ = infer_types(df.select(picks))
    return df.with_columns(typed.get_columns())


def _read_json(path: str, options: Dict[str, Any], log: Log) -> pl.DataFrame:
    text = decode_text(_open_bytes(path), "auto", log)
    if not text.strip():
        return pl.DataFrame()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        lines = [line for line in _lines(text) if line.strip()]
        try:
            data = [json.loads(line) for line in lines]
        except json.JSONDecodeError:
            raise ValueError(f"The file is not valid JSON: {exc}")
        log("Read as JSON Lines, one record per line.")
    return parse_iso_dates(frame_from_json(data))


def _read_jsonl(path: str, options: Dict[str, Any], log: Log) -> pl.DataFrame:
    records = []
    for n, line in enumerate(_lines(decode_text(_open_bytes(path), "auto", log)), 1):
        if line.strip():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Line {n} is not valid JSON: {exc}")
    return parse_iso_dates(frame_from_json(records)) if records else pl.DataFrame()


def _read_xml(path: str, options: Dict[str, Any], log: Log) -> tuple:
    from defusedxml import ElementTree
    root = ElementTree.fromstring(_open_bytes(path))

    def local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    # The rows are the element name that repeats most among siblings.
    best: List[Any] = []
    for parent in root.iter():
        groups: Dict[str, list] = {}
        for child in parent:
            groups.setdefault(child.tag, []).append(child)
        for group in groups.values():
            if len(group) > len(best) and any(len(e) or e.attrib for e in group):
                best = group
    records = []
    for element in best or [root]:
        row = {local(k): v for k, v in element.attrib.items()}
        for child in element:
            text = (child.text or "").strip() if not len(child) else " ".join(t.strip() for t in child.itertext() if t.strip())
            key = local(child.tag)
            row[key] = f"{row[key]}, {text}" if key in row else text
        records.append(row)
    df, meta, _ = infer_types(frame_from_json(records))
    return df, meta


def _read_pdf(path: str, options: Dict[str, Any], log: Log) -> tuple:
    import pdfplumber
    mode = str(options.get("pdfExtractionMode") or "tables").lower()
    with pdfplumber.open(path) as pdf:
        if mode in ("tables", "auto"):
            rows: List[list] = []
            header = None
            for page in pdf.pages:
                for table in page.extract_tables():
                    cleaned = [["" if c is None else str(c).replace("\n", " ").strip() for c in r] for r in table if any(r)]
                    if not cleaned:
                        continue
                    if header is None:
                        header = cleaned[0]
                        rows.append(header)
                        rows.extend(cleaned[1:])
                    else:
                        # A table that continues on the next page often repeats its header.
                        rows.extend(cleaned[1:] if cleaned[0] == header else cleaned)
            if len(rows) > 1:
                df, meta, _ = infer_types(frame_from_rows(rows))
                return df, meta
            log("No tables found in the PDF, so its text was read line by line.")
        lines = [(n, line.strip()) for n, page in enumerate(pdf.pages, 1)
                 for line in (page.extract_text() or "").splitlines() if line.strip()]
    if not lines:
        raise ValueError("This PDF holds no readable text. It is probably a scan, so use the Image Ingest or Gemini AI tool.")
    return pl.DataFrame({"Page": [n for n, _ in lines], "Text_Line": [t for _, t in lines]}), {}


def _read_text(path: str, options: Dict[str, Any], log: Log) -> pl.DataFrame:
    text = decode_text(_open_bytes(path), options.get("csvEncoding"), log)
    return pl.DataFrame({"Text": [line.rstrip() for line in text.splitlines() if line.strip()]}, schema={"Text": pl.String})


def _read_word(path: str, options: Dict[str, Any], log: Log) -> tuple:
    if path.lower().endswith(".doc"):
        raise ValueError("Old .doc files can't be read. Open the file in Word and save it as .docx.")
    from docx import Document
    doc = Document(path)
    if doc.tables:
        tables = [frame_from_rows([[c.text.strip() for c in row.cells] for row in t.rows]) for t in doc.tables]
        first = tables[0]
        same = [t for t in tables if t.columns == first.columns]
        if len(same) < len(tables):
            log(f"The document holds {len(tables)} tables. Read the {len(same)} that share the first table's columns.")
        df, meta, _ = infer_types(pl.concat(same))
        return df, meta
    return pl.DataFrame({"Paragraph": [p.text.strip() for p in doc.paragraphs if p.text.strip()]},
                        schema={"Paragraph": pl.String}), {}


def _read_image(path: str, options: Dict[str, Any], log: Log) -> pl.DataFrame:
    return pl.DataFrame({"FilePath": [path], "FileName": [os.path.basename(path)]})


READERS: Dict[str, Callable] = {
    "csv": _read_csv, "excel": _read_excel, "parquet": _read_parquet, "arrow": _read_arrow, "avro": _read_avro,
    "json": _read_json, "jsonl": _read_jsonl, "xml": _read_xml, "pdf": _read_pdf, "text": _read_text,
    "word": _read_word, "image": _read_image,
}


def excel_sheets(path: str) -> List[str]:
    import fastexcel
    return list(fastexcel.read_excel(path).sheet_names)
