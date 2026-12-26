"""Reading and writing every file format."""
import datetime as dt
import json
import os

import polars as pl
import pytest
from polars.testing import assert_frame_equal

DATA = pl.DataFrame({"id": [1, 2, 3], "name": ["Ann, \"A\"", "Bob\nB", "Zoë 名"], "amount": [1.5, None, -3.25], "ok": [True, False, None],
                     "day": [dt.date(2026, 1, 2), None, dt.date(1999, 12, 31)], "at": [dt.datetime(2026, 1, 2, 3, 4, 5), None, dt.datetime(2000, 1, 1)]})
FORMATS = {"csv": "csv", "excel": "xlsx", "parquet": "parquet", "json": "json", "jsonl": "jsonl", "arrow": "arrow", "avro": "avro"}


@pytest.mark.parametrize("fmt", FORMATS)
def test_round_trip_and_append(run, tmp_path, fmt):
    path = str(tmp_path / f"out.{FORMATS[fmt]}")
    run("fileOutput", {"outputPath": path, "outputFormat": fmt}, input=DATA)
    back = run("fileInput", {"filePath": path})
    assert_frame_equal(back.select(DATA.columns), DATA, check_dtypes=False)
    assert back.schema["day"].is_temporal() and back.schema["at"].is_temporal()
    run("fileOutput", {"outputPath": path, "outputFormat": fmt, "writeMode": "append"}, input=DATA)
    assert run("fileInput", {"filePath": path}).height == 6


def test_the_file_name_follows_the_format(run, tmp_path):
    run("fileOutput", {"outputPath": str(tmp_path / "x.csv"), "outputFormat": "parquet"}, input=DATA)
    assert [p.name for p in tmp_path.iterdir()] == ["x.parquet"]


@pytest.mark.parametrize("raw, check", [
    ("a;b\n1;2\n", {"a": [1], "b": [2]}), ("a\tb\n1\t2\n", {"a": [1], "b": [2]}), ("a|b\n1|2\n", {"a": [1], "b": [2]}),
    ("zip,price\n00123,$1,\n", None), ("n,n\n1,2\n", None), ("a,b\n1,2,3\n4\n", None), ("a,b\n", {"a": [], "b": []}),
    ("id,pct\n1,45%\n2,50%\n", {"id": [1, 2], "pct": [.45, .5]}),
])
def test_messy_csv(run, tmp_path, raw, check):
    path = tmp_path / "m.csv"
    path.write_text(raw)
    out = run("fileInput", {"filePath": str(path)})
    if check is not None:
        assert out.to_dict(as_series=False) == check


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252", "utf-16"])
def test_encodings(run, tmp_path, encoding):
    path = tmp_path / "e.csv"
    path.write_bytes("name,city\nZoë,Málaga\n".encode(encoding))
    assert run("fileInput", {"filePath": str(path)}).row(0) == ("Zoë", "Málaga")


def test_excel_sheets(run, tmp_path):
    from openpyxl import Workbook
    book = Workbook()
    book.active.title = "First"
    book.active.append(["a"]), book.active.append([1])
    other = book.create_sheet("Second")
    other.append(["a"]), other.append([2])
    path = str(tmp_path / "b.xlsx")
    book.save(path)
    assert run("fileInput", {"filePath": path})["a"].to_list() == [1]
    assert run("fileInput", {"filePath": path, "excelSheet": "Second"})["a"].to_list() == [2]
    assert sorted(run("fileInput", {"filePath": path, "excelSheet": "*"})["a"].to_list()) == [1, 2]


def test_wildcard_folder_and_dynamic_input(run, tmp_path):
    for name, extra in (("s1", ""), ("s2", ",x")):
        (tmp_path / f"{name}.csv").write_text(f"a{extra}\n1{',9' if extra else ''}\n")
    out = run("fileInput", {"filePath": str(tmp_path / "s*.csv"), "includeSourceFile": True})
    assert out["Source_File"].to_list() == ["s1.csv", "s2.csv"] and out["x"].to_list() == [None, 9]
    listing = run("folderInput", {"folderPath": str(tmp_path), "extensions": "csv"})
    assert listing["FileName"].to_list() == ["s1.csv", "s2.csv"]
    assert run("dynamicInput", {}, input=listing).height == 2


def test_json_xml_text_word_pdf(run, tmp_path):
    (tmp_path / "n.json").write_text(json.dumps([{"a": 1, "b": {"c": 2}}, {"a": 3}]))
    assert run("fileInput", {"filePath": str(tmp_path / "n.json")}).height == 2
    (tmp_path / "x.xml").write_text("<r><i id='1'><n>A</n></i><i id='2'><n>B</n></i></r>")
    assert "B" in run("fileInput", {"filePath": str(tmp_path / "x.xml")}).row(1)
    (tmp_path / "bomb.xml").write_text('<!DOCTYPE r [<!ENTITY a "x">]><r><i>&a;</i></r>')
    with pytest.raises(RuntimeError):
        run("fileInput", {"filePath": str(tmp_path / "bomb.xml")})
    (tmp_path / "t.txt").write_text("one\ntwo\n")
    assert run("fileInput", {"filePath": str(tmp_path / "t.txt")}).height == 2
    import docx
    doc = docx.Document()
    doc.add_paragraph("Hello Word")
    doc.save(tmp_path / "w.docx")
    assert "Hello Word" in str(run("fileInput", {"filePath": str(tmp_path / "w.docx")}).rows())


def test_a_missing_file_is_named(run):
    with pytest.raises(FileNotFoundError, match="nope.csv"):
        run("fileInput", {"filePath": "nope.csv"})
    with pytest.raises(ValueError, match="Choose a file"):
        run("fileInput", {})


def test_saving_a_chart_keeps_it_interactive_offline(run, tmp_path):
    chart = run("visualization", {"xAxis": "name", "yAxis": "amount"}, input=DATA)
    run("fileOutput", {"outputPath": str(tmp_path / "chart.html"), "outputFormat": "html"}, input=chart)
    page = (tmp_path / "chart.html").read_text()
    assert len(page) > 1_000_000 and "<script src=\"https://cdn" not in page


def test_switched_off_output_writes_nothing(run, tmp_path):
    run("fileOutput", {"outputPath": str(tmp_path / "x.csv"), "saveFile": False}, input=DATA)
    assert os.listdir(tmp_path) == []
