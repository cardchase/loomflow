"""Databases, clouds and web connectors. The ones that need a server run after `docker compose -f tests/services.compose.yml up -d --wait`."""
import base64
import datetime as dt
import http.server
import json
import os
import threading

import polars as pl
import pytest
from polars.testing import assert_frame_equal

LIVE = pytest.mark.skipif(not os.environ.get("LOOMFLOW_TEST_SERVICES"), reason="set LOOMFLOW_TEST_SERVICES=1 with the services running")
BUILDER = {"connection_mode": "Credentials Builder"}
SERVERS = {
    "PostgreSQL": {"db_host": "127.0.0.1", "db_port": "55432", "db_name": "postgres", "db_user": "postgres", "db_password": "p@ss/word1"},
    "MySQL": {"db_host": "127.0.0.1", "db_port": "53306", "db_name": "loom", "db_user": "root", "db_password": "p@ss/word1"},
    "Microsoft SQL Server": {"db_host": "127.0.0.1", "db_port": "51433", "db_name": "master", "db_user": "sa", "db_password": "P@ss/word1"},
    "Oracle": {"db_host": "127.0.0.1", "db_port": "51521", "db_name": "FREEPDB1", "db_user": "loom", "db_password": "Passw0rd1"},
}
CREATE, APPEND, DROP = "Create New Table (Fail if exists)", "Append Existing", "Overwrite Table (Drop)"
CLEAR, UPDATE, UPSERT = "Overwrite Data (Delete)", "Update; Warn on Update Failure", "Update; Insert if New (Upsert)"
DATA = pl.DataFrame({
    "id": [1, 2, 3], "Full Name": ["Ann O'Neil", "名前 😀", None], "amount": [1.25, float("nan"), -3.5], "big": [9_007_199_254_740_993, None, -1],
    "day": [dt.date(2026, 1, 2), None, dt.date(1999, 12, 31)], "at": [dt.datetime(2026, 1, 2, 3, 4, 5, 678000), None, dt.datetime(2000, 1, 1)], "ok": [True, False, None]})


@pytest.fixture(params=["SQLite (Local File)", *[pytest.param(s, marks=LIVE) for s in SERVERS]])
def db(request, tmp_path):
    server = SERVERS.get(request.param) or {"db_host": str(tmp_path / "t.db")}
    return {**BUILDER, "db_dialect": request.param, **server}


def test_database_write_modes(run, db):
    ask = lambda q="SELECT * FROM loom_test ORDER BY id": run("databaseInput", {**db, "query": q})
    save = lambda df, mode, **extra: run("databaseOutput", {**db, "table_name": "loom_test", "write_mode": mode, **extra}, input=df)
    save(DATA, DROP)
    back = ask()
    assert back["Full Name"].to_list() == DATA["Full Name"].to_list() and back["big"].to_list() == DATA["big"].to_list()
    assert back["amount"].to_list() == [1.25, None, -3.5]
    at = back["at"].to_list() if back.schema["at"].is_temporal() else [dt.datetime.fromisoformat(v) if v else None for v in back["at"]]
    assert at == DATA["at"].to_list()
    assert [None if v is None else bool(v) for v in back["ok"]] == [True, False, None]
    assert [str(v)[:10] if v else None for v in back["day"]] == ["2026-01-02", None, "1999-12-31"]

    with pytest.raises(ValueError, match="already exists"):
        save(DATA, CREATE)
    save(DATA, APPEND)
    assert ask().height == 6
    save(DATA, CLEAR)
    assert ask().height == 3
    change = pl.DataFrame({"id": [2, 9], "Full Name": ["Bea", "New"]})
    save(change, UPDATE, primary_keys=["id"])
    assert "1 incoming rows have no match" in run.logs
    assert ask()["Full Name"].to_list() == ["Ann O'Neil", "Bea", None]
    save(change, UPSERT, primary_keys=["id"])
    back = ask()
    assert back["id"].to_list() == [1, 2, 3, 9] and back["Full Name"][3] == "New" and back["amount"][0] == 1.25

    # A write that fails part of the way leaves the old rows in place.
    with pytest.raises(ValueError, match="no column for nope"):
        save(pl.DataFrame({"id": [5], "nope": [1]}), CLEAR)
    if db["db_dialect"] != "SQLite (Local File)":  # SQLite stores any type in any column.
        with pytest.raises(RuntimeError, match="Nothing was written"):
            save(pl.DataFrame({"id": ["not a number"]}), CLEAR)
    assert ask().height == 4


def test_database_rejects_writes_through_queries(run, db):
    run("databaseOutput", {**db, "table_name": "loom_reject", "write_mode": DROP}, input=DATA)
    for query in ("DROP TABLE loom_reject", "DELETE FROM loom_reject", "SELECT 1; DROP TABLE loom_reject", "WITH x AS (SELECT 1 AS a) DELETE FROM loom_reject", "/* hi */ UPDATE loom_reject SET id = 1"):
        with pytest.raises(Exception, match="only reads|one query"):
            run("databaseInput", {**db, "query": query})
    assert run("databaseInput", {**db, "query": "SELECT id FROM loom_reject WHERE id = 1 -- drop table;"}).height == 1
    empty = run("databaseInput", {**db, "query": "SELECT id FROM loom_reject WHERE id = 99"})
    assert empty.columns == ["id"] and empty.height == 0


def test_database_errors_never_show_the_password(run, db):
    if "db_password" not in db:
        with pytest.raises(ValueError, match="not found"):
            run("databaseInput", {**db, "db_host": "/nope/x.db", "query": "SELECT 1"})
        return
    with pytest.raises(RuntimeError) as failure:
        run("databaseInput", {**db, "db_password": "Wrong-secret-1", "query": "SELECT 1 FROM x"})
    assert "Wrong-secret-1" not in str(failure.value) + run.logs


@LIVE
def test_schemas_and_connection_strings(run):
    raw = {"connection_mode": "Raw Connection String", "db_uri": "postgresql://postgres:p%40ss%2Fword1@127.0.0.1:55432/postgres"}
    assert run("databaseInput", {**raw, "query": "SELECT 5 AS n, '10%' AS pct, 1.10::numeric AS m"}).row(0) == (5, "10%", 1.1)
    run("databaseOutput", {**raw, "table_name": "public.loom_schema", "write_mode": DROP}, input=DATA)
    assert run("databaseInput", {**raw, "query": "SELECT count(*) AS n FROM public.loom_schema"}).item() == 3
    with pytest.raises(Exception, match="system table"):
        run("databaseOutput", {**raw, "table_name": "pg_catalog.pg_class"}, input=DATA)


def test_passwords_can_come_from_the_environment(run, monkeypatch, tmp_path):
    from app.registry import get_class
    monkeypatch.setenv("MY_PASS", "abc")
    assert get_class("databaseInput")("1", {"db_password": "env:MY_PASS"}).secret("db_password") == "abc"
    monkeypatch.delenv("MY_PASS")
    with pytest.raises(ValueError, match="MY_PASS"):
        get_class("databaseInput")("1", {"db_password": "env:MY_PASS"}).secret("db_password")


# -- cloud storage

def cloud_checks(run, name, settings):
    for fmt in ("csv", "parquet", "excel", "json"):
        run(f"{name}_out", {**settings, "path": f"folder/year 2026/{fmt}_1", "file_format": fmt}, input=DATA.drop("amount"))
        ending = "xlsx" if fmt == "excel" else fmt
        back = run(f"{name}_in", {**settings, "path": f"folder/year 2026/{fmt}_1.{ending}"})
        assert_frame_equal(back.select("id", "Full Name", "big"), DATA.select("id", "Full Name", "big"), check_dtypes=False) if fmt != "excel" else None
        assert back.height == 3
    run(f"{name}_out", {**settings, "path": "folder/year 2026/csv_2.csv"}, input=DATA)
    many = run(f"{name}_in", {**settings, "path": "folder/*/csv_*.csv"})
    assert many.height == 6 and many["Source_File"].n_unique() == 2
    with pytest.raises(Exception, match="not found"):
        run(f"{name}_in", {**settings, "path": "missing.csv"})
    with pytest.raises(Exception, match="No files match"):
        run(f"{name}_in", {**settings, "path": "missing*.csv"})


def test_s3(run):
    boto3 = pytest.importorskip("boto3")
    server = pytest.importorskip("moto.server").ThreadedMotoServer(port=0)
    server.start()
    try:
        host, port = server.get_host_and_port()
        settings = {"bucket": "data", "access_key": "k", "secret_key": "s", "region": "us-east-1", "endpoint_url": f"http://127.0.0.1:{port}"}
        boto3.client("s3", aws_access_key_id="k", aws_secret_access_key="s", region_name="us-east-1", endpoint_url=settings["endpoint_url"]).create_bucket(Bucket="data")
        cloud_checks(run, "s3", settings)
        assert run("s3_in", {**settings, "bucket": "", "path": "s3://data/folder/year 2026/csv_1.csv"}).height == 3
        with pytest.raises(Exception, match="not found"):
            run("s3_out", {**settings, "bucket": "nope", "path": "a.csv"}, input=DATA)
    finally:
        server.stop()


AZURITE_KEY = "Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw=="  # Published in the emulator's own docs.


@LIVE
def test_azure(run):
    from azure.storage.blob import BlobServiceClient
    account = "http://127.0.0.1:50000/devstoreaccount1"
    client = BlobServiceClient(account, credential=AZURITE_KEY)
    if not client.get_container_client("data").exists():
        client.create_container("data")
    cloud_checks(run, "azure", {"bucket": "data", "account_name": account, "account_key": AZURITE_KEY})
    connection = f"DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey={AZURITE_KEY};BlobEndpoint={account};"
    assert run("azure_in", {"bucket": "data", "connection_string": connection, "path": "folder/year 2026/csv_1.csv"}).height == 3
    with pytest.raises(RuntimeError, match="refused"):
        run("azure_in", {"bucket": "data", "account_name": account, "account_key": base64.b64encode(b"wrong").decode(), "path": "x.csv"})


@LIVE
def test_google_cloud_storage(run, monkeypatch):
    monkeypatch.setenv("STORAGE_EMULATOR_HOST", "http://127.0.0.1:54443")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test")
    from google.cloud import storage
    client = storage.Client.create_anonymous_client()
    if not client.bucket("data").exists():
        client.create_bucket("data")
    cloud_checks(run, "gcs", {"bucket": "data"})


# -- web

@pytest.fixture
def site():
    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            length = int(self.headers.get("Content-Length") or 0)
            seen.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": self.rfile.read(length).decode(), "method": self.command})
            routes = {
                "/list": ("application/json", json.dumps({"data": {"items": [{"id": 1, "x": {"y": 2}}, {"id": 2}]}, "next": "/list2"})),
                "/list2": ("application/json", json.dumps({"data": {"items": [{"id": 3}]}, "next": "http://elsewhere.invalid/x"})),
                "/data.csv": ("text/csv", "a,b\n1,2\n"), "/city/New%20York": ("application/json", '{"temp": 5}'), "/city/Pune": ("application/json", '{"temp": 30}'),
            }
            kind, body = routes.get(self.path, ("text/plain", "missing"))
            self.send_response(200 if self.path in routes else 404)
            self.send_header("Content-Type", kind)
            self.end_headers()
            self.wfile.write(body.encode())
        do_POST = do_GET

        def log_message(self, *a):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", seen
    server.shutdown()


def test_web_api(run, site):
    url, seen = site
    out = run("download", {"url": f"{url}/list", "json_path": "data.items", "auth": "bearer", "token": "T0K"})
    assert out["id"].to_list() == [1, 2] and seen[-1]["auth"] == "Bearer T0K"
    with pytest.raises(RuntimeError, match="another site"):  # The token must not travel to a different server.
        run("download", {"url": f"{url}/list", "json_path": "data.items", "next_path": "next"})
    assert run("download", {"url": f"{url}/data.csv"}).row(0) == (1, 2)
    out = run("download", {"url": url + "/city/{City}"}, input=pl.DataFrame({"City": ["New York", "Pune"]}))
    assert out["temp"].to_list() == [5, 30] and out["City"].to_list() == ["New York", "Pune"]
    run("download", {"url": f"{url}/list", "method": "POST", "body": '{"q": "{City}"}'}, input=pl.DataFrame({"City": ['a"b']}))
    assert json.loads(seen[-1]["body"]) == {"q": 'a"b'}
    with pytest.raises(RuntimeError, match="404"):
        run("download", {"url": f"{url}/none"})


def test_file_input_reads_a_web_address(run, site):
    assert run("fileInput", {"filePath": f"{site[0]}/data.csv"}).row(0) == (1, 2)
