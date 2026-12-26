"""How workflows run: order, branches, caching, errors and stopping."""
import threading
import time

import pytest

from app.cache import cache_manager
from app.engine import AlreadyRunningError, execute_pipeline


def node(id, type, parameters=None, **extra):
    return {"id": id, "type": type, "parameters": parameters or {}, "data": {"label": id}, **extra}


def wire(source, target, sp="output", tp="input"):
    return {"source": source, "target": target, "sourcePort": sp, "targetPort": tp}


def text(id, content, **extra):
    return node(id, "textInput", {"textContent": content, "delimiter": "auto", "has_header": True}, **extra)


def go(nodes, edges, session):
    return execute_pipeline({"session_id": session, "nodes": nodes, "edges": edges})


BASE = "id,v\n1,10\n2,20\n3,30"


def test_branches_and_joins():
    out = go([text("1", BASE), node("2", "filter", {"conditions": [{"column": "v", "operator": ">", "value": "15"}]}), node("3", "count_records"),
              node("4", "join", {"left_keys": ["id"], "right_keys": ["id"]}), node("5", "browse")],
             [wire("1", "2"), wire("2", "3", "false"), wire("1", "4", tp="left"), wire("2", "4", "true", "right"), wire("4", "5", "J")], "s-branch")
    assert out["status"] == "success", out["global_logs"]
    assert out["results"]["3"]["preview"] == [{"Count": 1}] and out["results"]["5"]["row_count"] == 2
    assert out["results"]["2"]["ports"]["true"]["row_count"] == 2


def test_a_failure_stops_only_what_follows_it():
    out = go([text("1", BASE), node("2", "sort", {"rules": [{"column": "gone"}]}), node("3", "browse"), node("4", "count_records")], [wire("1", "2"), wire("2", "3"), wire("1", "4")], "s-fail")
    assert out["status"] == "error" and set(out["failed_nodes"]) == {"2"} and out["results"]["3"]["status"] == "skipped" and out["results"]["4"]["status"] == "success"
    assert "gone" in out["results"]["2"]["error"]


def test_saved_files_run_too():
    out = go([{"id": "1", "type": "textInput", "data": {"parameters": {"textContent": BASE}}}, {"id": "2", "type": "filter", "data": {"parameters": {}}}, {"id": "3", "type": "browse", "data": {}}],
             [{"source": "1", "target": "2", "sourceHandle": "output", "targetHandle": "input"}, {"source": "2", "target": "3", "sourceHandle": "true", "targetHandle": "input"}], "s-file")
    assert out["status"] == "success" and out["results"]["3"]["row_count"] == 3


def test_loops_unknown_tools_and_missing_inputs():
    assert "loops back" in go([node("1", "sort"), node("2", "sort")], [wire("1", "2"), wire("2", "1")], "s-loop")["error"]
    assert "no tool of type" in go([node("1", "nope")], [], "s-unknown")["results"]["1"]["error"]
    assert "Connect data" in go([node("1", "sort")], [], "s-missing")["results"]["1"]["error"]
    assert go([], [], "s-empty")["status"] == "success"


def test_cached_tool_is_not_run_again():
    slow = node("2", "python_code", {"code": "import random\ndf_out = df.with_columns(pl.lit(random.random()).alias('r'))", "isCached": True})
    nodes, edges = [text("1", BASE), slow, node("3", "browse")], [wire("1", "2"), wire("2", "3")]
    first = go(nodes, edges, "s-cache")["results"]["3"]["preview"]
    second = go(nodes, edges, "s-cache")
    assert second["results"]["3"]["preview"] == first and second["results"]["1"]["status"] == "skipped"
    cache_manager.drop("s-cache")  # As if the app was restarted.
    assert go(nodes, edges, "s-cache")["results"]["3"]["preview"] == first


def test_a_cached_result_is_dropped_when_something_before_it_changes():
    def flow(content, code="df_out = df"):
        out = go([text("1", content), node("2", "python_code", {"code": code, "isCached": True}), node("3", "browse")], [wire("1", "2"), wire("2", "3")], "s-stale")
        return out["results"]["3"]["preview"], out["results"]["1"]["status"]
    assert flow("a\n1") == ([{"a": 1}], "success")
    assert flow("a\n1") == ([{"a": 1}], "skipped")
    assert flow("a\n2") == ([{"a": 2}], "success")
    assert flow("a\n2", "df_out = df * 10") == ([{"a": 20}], "success")


def test_switched_off_container():
    out = go([text("1", BASE), {"id": "c", "type": "container", "data": {"enabled": False}}, node("2", "sort", {"rules": [{"column": "gone"}]}, parentId="c")], [wire("1", "2")], "s-off")
    assert out["status"] == "success" and out["results"]["2"]["status"] == "skipped"


def test_stop_and_run_twice():
    nodes = [node("1", "python_code", {"code": "import time\ntime.sleep(20)"}), node("2", "browse")]
    result = {}
    thread = threading.Thread(target=lambda: result.update(go(nodes, [wire("1", "2")], "s-stop")))
    thread.start()
    time.sleep(1)
    with pytest.raises(AlreadyRunningError):
        go(nodes, [], "s-stop")
    cache_manager.get_cache("s-stop").cancel_pipeline()
    thread.join(8)
    assert not thread.is_alive() and result["status"] == "cancelled"


def test_two_workflows_at_once_keep_apart():
    results = {}
    run = lambda i: results.__setitem__(i, go([text("1", f"a\n{i}"), node("2", "browse")], [wire("1", "2")], f"s-par{i}"))
    threads = [threading.Thread(target=run, args=(i,)) for i in range(6)]
    [t.start() for t in threads], [t.join() for t in threads]
    assert all(results[i]["results"]["2"]["preview"] == [{"a": i}] for i in range(6))
