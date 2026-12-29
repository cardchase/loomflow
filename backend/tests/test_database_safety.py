"""What happens to a table when a write goes wrong, and to numbers and text on the way in and out."""
import decimal

import polars as pl
import pytest
from test_connectors import APPEND, CREATE, DROP, UPSERT, db  # noqa: F401

from app.tools.base import CancelledError, SecurityError
from app.utils.db import _to_frame, check_read_only

OLD = pl.DataFrame({"id": [1, 2], "name": ["old", "rows"]})
NEW = pl.DataFrame({"id": range(25_000), "city": ["北京"] * 25_000})


def ask(run, db, query):  # noqa: F811
    return run("databaseInput", {**db, "query": query})


def stop_half_way(run, db, table, mode):  # noqa: F811
    """Fails after the first 10,000 rows were sent."""
    from app.registry import get_class
    node = get_class("databaseOutput")("1", {**db, "table_name": table, "write_mode": mode})
    calls = []
    node.is_cancelled = lambda: bool(calls.append(1)) or len(calls) > 1
    with pytest.raises(CancelledError):
        node.execute({"input": NEW})
    assert len(calls) == 2


def test_a_failed_replacement_keeps_the_old_table(run, db):  # noqa: F811
    run("databaseOutput", {**db, "table_name": "loom_safe", "write_mode": DROP}, input=OLD)
    stop_half_way(run, db, "loom_safe", DROP)
    assert ask(run, db, "SELECT id, name FROM loom_safe ORDER BY id").rows() == OLD.rows()
    run("databaseOutput", {**db, "table_name": "loom_safe", "write_mode": DROP}, input=NEW)
    assert ask(run, db, "SELECT count(*) AS n, min(city) AS c FROM loom_safe").row(0) == (25_000, "北京")


@pytest.mark.parametrize("mode", [CREATE, APPEND])
def test_a_failed_first_write_leaves_no_table(run, db, mode):  # noqa: F811
    name = f"loom_first_{mode[:3].lower()}"
    run("databaseOutput", {**db, "table_name": name, "write_mode": DROP}, input=OLD)
    from sqlalchemy import text

    from app.registry import get_class
    from app.utils.db import build_url, open_engine
    engine = open_engine(build_url(get_class("databaseOutput")("1", db), reading=False))
    with engine.begin() as conn:
        conn.execute(text(f"DROP TABLE {name}"))
    stop_half_way(run, db, name, mode)
    import sqlalchemy as sa
    assert not [t for t in sa.inspect(engine).get_table_names() if t.startswith((name, "loomflow_"))]
    run("databaseOutput", {**db, "table_name": name, "write_mode": CREATE}, input=OLD)
    run("databaseOutput", {**db, "table_name": name, "write_mode": UPSERT, "primary_keys": ["id"]}, input=pl.DataFrame({"id": [2, 3], "name": ["名前", "x"]}))
    assert ask(run, db, f"SELECT name FROM {name} ORDER BY id")["name"].to_list() == ["old", "名前", "x"]


def test_reading_never_writes(run, db):  # noqa: F811
    for query in ("SELECT * INTO [dbo].[copy] FROM a", "SELECT * INTO dbo.copy FROM a", 'SELECT * INTO "copy" FROM a', "SELECT 1 /*! INTO OUTFILE '/tmp/x' */",
                  "SELECT 1 /*!50000 INTO OUTFILE '/tmp/x' */"):
        with pytest.raises(SecurityError):
            check_read_only(query)
    assert check_read_only("SELECT 1 /* INTO OUTFILE 'x' */ AS a")


def test_long_decimals_keep_every_digit():
    d = decimal.Decimal
    df = _to_frame(["a", "b", "c"], [[(d("12345678901234567.89"), d("1.10"), d("NaN")), (None, None, d("12345678901234567.89")), (d("0.1"), d("2"), None)]], lambda m: None)
    assert df["a"].to_list() == [d("12345678901234567.89"), None, d("0.1")]
    assert df["b"].to_list() == [1.1, None, 2.0]
    assert df["c"].to_list() == ["NaN", "12345678901234567.89", None]
