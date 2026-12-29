"""Files that are written must read back the same, and adding to a file must never damage it."""
import datetime as dt

import polars as pl
import pytest
from openpyxl import load_workbook

from app.utils import writers
from app.utils.readers import read_file
from app.utils.writers import write_file

ZONED = pl.Series([dt.datetime(2024, 1, 1, 12), None]).dt.replace_time_zone("Europe/Paris")
ODD = {"time": [dt.time(1, 2), None], "zoned": ZONED, "category": pl.Series(["a", None], dtype=pl.Categorical), "length": [dt.timedelta(hours=5), None],
       "bytes": [b"ab", None], "small": pl.Series([1, 2], dtype=pl.UInt8), "empty": [None, None], "money": pl.Series(["1.25", None]).cast(pl.Decimal(20, 2)), "list": [[1, 2], None]}


@pytest.mark.parametrize("fmt", list(writers.EXTENSION_FOR))
def test_every_column_type_can_be_saved(tmp_path, fmt):
    path = str(tmp_path / f"all{writers.EXTENSION_FOR[fmt]}")
    write_file(pl.DataFrame(ODD), path, fmt)
    if fmt != "html":
        assert read_file(path)[0].height >= 1


@pytest.mark.parametrize("sep, encoding", [(";", "utf-8"), ("|", "utf-8"), (",", "cp1252"), (";", "utf-16"), (",", "utf-8-sig")])
@pytest.mark.parametrize("end", ["\n", ""])
def test_added_rows_follow_the_existing_csv(tmp_path, sep, encoding, end):
    path = tmp_path / "old.csv"
    path.write_bytes(f"naïve{sep}b\nüx{sep}2{end}".encode(encoding))
    write_file(pl.DataFrame({"b": [4], "naïve": ["é, ; |"]}), str(path), "csv", "append")
    assert read_file(str(path))[0].rows() == [("üx", 2), ("é, ; |", 4)]


def test_text_the_old_file_cannot_hold_is_refused(tmp_path):
    path = tmp_path / "old.csv"
    path.write_bytes("né\nü\n".encode("cp1252"))
    with pytest.raises(ValueError, match="Windows-1252"):
        write_file(pl.DataFrame({"né": ["北京"]}), str(path), "csv", "append")
    assert path.read_bytes() == "né\nü\n".encode("cp1252")


def test_a_failed_append_is_cut_back(tmp_path, monkeypatch):
    path = tmp_path / "a.csv"
    path.write_text("a\n1\n")
    real = open

    class Full:
        def __init__(self, handle):
            self.handle = handle

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.handle.close()

        def write(self, data):
            self.handle.write(data[:2])
            raise OSError("No space left on device")

        def __getattr__(self, name):
            return getattr(self.handle, name)
    monkeypatch.setattr(writers, "open", lambda p, mode="r", **k: Full(real(p, mode, **k)) if mode == "r+b" else real(p, mode, **k), raising=False)
    with pytest.raises(OSError):
        write_file(pl.DataFrame({"a": [12345]}), str(path), "csv", "append")
    assert path.read_text() == "a\n1\n"


@pytest.mark.parametrize("mode", ["overwrite", "append"])
def test_excel_edge_cases(tmp_path, mode):
    path, notes = str(tmp_path / "x.xlsx"), []
    df = pl.DataFrame({"text": ["=1+1", "#N/A", "a\x01b", "x" * 40_000], "id": [-1234567890123456789, 1, 2, 3],
                       "old": [dt.date(1850, 5, 1), None, None, dt.date(2024, 1, 1)]})
    if mode == "append":
        write_file(df.clear(), path, "excel")
    write_file(df, path, "excel", mode, log=notes.append)
    rows = list(load_workbook(path).active.iter_rows(min_row=2, max_row=5))
    assert [r[0].data_type for r in rows] == ["s"] * 4  # Never "f": text must not run as a formula.
    assert rows[0][0].value == "=1+1" and rows[2][0].value == "ab" and len(rows[3][0].value) == 32_767
    assert rows[0][1].value == "-1234567890123456789" and rows[0][2].value == "1850-05-01"
    assert any("cut off" in n for n in notes) and any("1900" in n for n in notes)


def test_json_lines_with_unusual_line_characters(tmp_path):
    path, text = str(tmp_path / "a.jsonl"), "x\u2028y\x85z"
    write_file(pl.DataFrame({"a": [text, "b"]}), path, "jsonl")
    assert read_file(path)[0]["a"].to_list() == [text, "b"]
    csv_path = tmp_path / "a.csv"
    csv_path.write_text(f"title\na,b\n{text},1\n", encoding="utf-8")
    assert read_file(str(csv_path), "csv", {"csvSkipRows": 1})[0].row(0) == (text, 1)


def test_two_runs_writing_one_file_do_not_mix(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    path = str(tmp_path / "same.csv")
    frames = [pl.DataFrame({"n": [i] * 50_000}) for i in range(8)]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda df: write_file(df, path, "csv"), frames))
    out = read_file(path)[0]
    assert out.height == 50_000 and out["n"].n_unique() == 1 and len(list(tmp_path.iterdir())) == 1
