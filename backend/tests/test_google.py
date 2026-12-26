"""Google Sheets and Gemini against a stand-in, since the real services need someone's account."""
import re
import types
from urllib.parse import unquote

import polars as pl
import pytest


class FakeSheets:
    """Answers the Google Sheets v4 requests that gspread sends, with the cells kept in memory."""

    def __init__(self, tabs):
        self.tabs = tabs
        self.size = {t: [1000, 26] for t in tabs}

    def request(self, method, url, headers=None, params=None, json=None, **kwargs):
        path = unquote(url.split("/spreadsheets/")[1])
        params = dict(params or {})
        body = {}
        if "/values" not in path and not path.endswith(":batchUpdate"):
            body = {"spreadsheetId": path, "properties": {"title": "Book"}, "sheets": [
                {"properties": {"sheetId": i, "title": t, "index": i, "gridProperties": {"rowCount": self.size[t][0], "columnCount": self.size[t][1]}}} for i, t in enumerate(self.tabs)]}
        elif path.endswith("/values:batchClear"):
            [self._clear(r) for r in json["ranges"]]
        elif path.endswith(":batchUpdate"):
            for change in json["requests"]:
                if "addSheet" in change:
                    props = change["addSheet"]["properties"]
                    self.tabs[props["title"]], self.size[props["title"]] = [], [props["gridProperties"]["rowCount"], props["gridProperties"]["columnCount"]]
                    body = {"replies": [{"addSheet": {"properties": {**props, "sheetId": len(self.tabs) - 1, "index": len(self.tabs) - 1}}}]}
                else:
                    props = change["updateSheetProperties"]["properties"]
                    self.size[list(self.tabs)[props["sheetId"]]] = [props["gridProperties"]["rowCount"], props["gridProperties"]["columnCount"]]
        else:
            area = path.split("/values/")[1]
            tab, first_row, _, last_row, _ = self._area(area.removesuffix(":append"))
            if method == "get":
                rows = self.tabs[tab][first_row:last_row]
                body = {"range": area, "majorDimension": "ROWS", "values": [[str(c) for c in r] for r in rows]} if rows else {"range": area}
            else:
                assert params.get("valueInputOption") == "RAW"
                assert len(json["values"]) <= 5000
                at = len(self.tabs[tab]) if area.endswith(":append") else first_row
                assert at + len(json["values"]) <= self.size[tab][0] or area.endswith(":append")
                self.tabs[tab][at:at + len(json["values"])] = json["values"]
        return types.SimpleNamespace(ok=True, status_code=200, json=lambda: body, text="")

    @staticmethod
    def _area(area):
        tab, _, cells = area.partition("!")
        found = re.fullmatch(r"([A-Z]*)(\d*)(?::([A-Z]*)(\d*))?", cells or "")
        first = int(found[2]) - 1 if found and found[2] else 0
        last = int(found[4]) if found and found[4] else None
        return tab.strip("'"), first, found[1] if found else "", last, found[3] if found else ""

    def _clear(self, area):
        tab, first, column, last, _ = self._area(area)
        if column == "A":
            del self.tabs[tab][first:]


LINK = "https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/edit#gid=0"


@pytest.fixture
def sheets(monkeypatch):
    import gspread

    from app.utils import google_auth
    fake = FakeSheets({"Sheet1": [["id", "cost"], ["1", "$1,200.50"], ["2", ""]], "Old": [["id", "note"], [1, "a"], [2, "b"], [3, "c"]]})
    from google.auth.credentials import AnonymousCredentials
    client = gspread.Client(auth=AnonymousCredentials(), session=fake)
    monkeypatch.setattr(google_auth, "client", lambda: client)
    monkeypatch.setattr(google_auth, "credentials", lambda: object())
    return fake.tabs


def test_reading_a_sheet(run, sheets):
    out = run("google_sheets_in", {"spreadsheet_id_or_url": LINK})
    assert out.to_dict(as_series=False) == {"id": [1, 2], "cost": [1200.5, None]}
    assert run("google_sheets_in", {"spreadsheet_id_or_url": LINK, "worksheet_name": "Old"}).height == 3
    with pytest.raises(ValueError, match="no tab called 'Nope'"):
        run("google_sheets_in", {"spreadsheet_id_or_url": LINK, "worksheet_name": "Nope"})


def test_writing_a_sheet(run, sheets):
    data = pl.DataFrame({"note": ["=1+1"], "id": [9]})
    run("google_sheets_out", {"spreadsheet_id_or_url": LINK, "worksheet_name": "Old", "write_mode": "Append"}, input=data)
    assert sheets["Old"][-1] == [9, "=1+1"]
    run("google_sheets_out", {"spreadsheet_id_or_url": LINK, "worksheet_name": "Old"}, input=data)
    assert sheets["Old"] == [["note", "id"], ["=1+1", 9]]
    run("google_sheets_out", {"spreadsheet_id_or_url": LINK, "worksheet_name": "New"}, input=pl.DataFrame({"n": range(12_000)}))
    assert len(sheets["New"]) == 12_001 and sheets["New"][-1] == [11_999]
    with pytest.raises(ValueError, match="no column for other"):
        run("google_sheets_out", {"spreadsheet_id_or_url": LINK, "worksheet_name": "Old", "write_mode": "Append"}, input=pl.DataFrame({"other": [1]}))


class FakeModels:
    def __init__(self):
        self.prompts = []

    def generate_content(self, model, contents, config=None):
        self.prompts.append(contents[0])
        return types.SimpleNamespace(text=f" answer {len(self.prompts)} ")


@pytest.fixture
def gemini(monkeypatch):
    from app.utils import gemini
    models = FakeModels()
    monkeypatch.setattr(gemini, "client", lambda key="": types.SimpleNamespace(models=models))
    return models


def test_gemini_asks_once_per_row(run, gemini):
    out = run("gemini_ai", {"input_column": "Review", "prompt_template": "Mood of: {Input}", "api_key": "k"}, input=pl.DataFrame({"Review": ["good", "bad"]}))
    assert sorted(out["AI_Response"].to_list()) == ["answer 1", "answer 2"]
    assert sorted(gemini.prompts) == ["Mood of: bad", "Mood of: good"]


def test_gemini_without_a_key_says_so(run, monkeypatch):
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="Gemini API key"):
        run("gemini_ai", {"input_column": "a"}, input=pl.DataFrame({"a": ["x"]}))


def test_sheets_need_a_sign_in(run):
    with pytest.raises(Exception, match="Sign in"):
        run("google_sheets_out", {"spreadsheet_id_or_url": LINK}, input=pl.DataFrame({"a": [1]}))
