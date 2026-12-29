"""The web server: files, runs, saved workflows, schedules and who may talk to it."""
import json
import os
import time

import pytest
from fastapi.testclient import TestClient

from app.paths import EXAMPLES_DIR, UPLOAD_DIR


@pytest.fixture(scope="module")
def web():
    from app.main import app
    with TestClient(app) as client:
        yield client


FLOW = {"nodes": [{"id": "1", "type": "textInput", "data": {"parameters": {"textContent": "a\n1\n2"}}}, {"id": "2", "type": "browse", "data": {}}],
        "edges": [{"source": "1", "target": "2", "sourceHandle": "output", "targetHandle": "input"}]}


def test_tools_and_functions(web):
    tools = web.get("/api/tools").json()["tools"]
    assert len(tools) == len({t["id"] for t in tools}) > 60
    for tool in tools:
        assert tool["description"] and tool["icon"] and all(p.get("label") for p in tool["inputs"] + tool["outputs"]), tool["id"]
    assert len(web.get("/api/sandbox/tools").json()["tools"]) == len(tools) + 2
    assert any(f["name"] == "IIF" for f in web.get("/api/functions").json()["functions"])


def test_other_websites_are_refused(web):
    assert web.get("/api/health", headers={"host": "evil.example"}).status_code == 400
    assert web.post("/api/cancel", headers={"origin": "https://evil.example"}).status_code == 403
    assert web.post("/api/cancel", headers={"origin": "null"}).status_code == 403
    assert web.post("/api/cancel", headers={"origin": "http://localhost:5173"}).status_code == 200
    assert web.post("/api/cancel", headers={"origin": "http://testserver"}).status_code == 200


def test_upload_scan_and_sheets(web):
    send = lambda name, body: web.post("/api/upload", files={"file": (name, body)}).json()
    first = send("up.csv", b"a,b\n1,2\n")
    assert first["filePath"] == "up.csv" and first["schema"][0]["name"] == "a" and first["row_count"] == 1
    assert send("up.csv", b"a,b\n1,2\n")["filePath"] == "up.csv"
    assert send("up.csv", b"a\n9\n")["filePath"] == "up (2).csv"
    assert send("../../escape.csv", b"a\n1\n")["filePath"] == "escape.csv" and os.path.exists(os.path.join(UPLOAD_DIR, "escape.csv"))
    assert send("broken.xlsx", b"not excel")["warning"]
    scan = web.post("/api/tools/file-scan", json={"file_path": "up.csv", "options": {"csvHeader": False}}).json()
    assert scan["detected_type"] == "csv" and scan["row_count"] == 2
    assert web.post("/api/tools/file-scan", json={"file_path": "nope.csv"}).status_code == 404
    assert not [f for f in os.listdir(UPLOAD_DIR) if f.startswith(".upload")]


def test_images_only(web):
    assert web.get("/api/local-image", params={"path": "/etc/passwd"}).status_code == 400
    assert web.get("/api/local-image", params={"path": "no.png"}).status_code == 404


def test_run_status_data_and_download(web):
    out = web.post("/api/execute", json={**FLOW, "session_id": "web"}).json()
    assert out["status"] == "success"
    status = web.get("/api/status", params={"session_id": "web"}).json()
    assert status["statuses"]["2"]["row_count"] == 2 and not status["is_running"]
    later = web.get("/api/status", params={"session_id": "web", "since": status["version"]}).json()
    assert later["statuses"]["2"] == {"status": "success"}
    assert web.get("/api/node/data", params={"session_id": "web", "node_id": "1", "offset": 1}).json() == {"rows": [{"a": 2}], "row_count": 2}
    assert web.get("/api/download/csv", params={"session_id": "web", "nodeId": "1"}).content == b"\xef\xbb\xbfa\n1\n2\n"
    column = web.get("/api/node/profile", params={"session_id": "web", "node_id": "1"}).json()["columns"][0]
    assert column["min"] == 1 and column["mean"] == 1.5 and sum(column["bins"]) == 2 and column["nulls"] == 0
    web.delete("/api/session/web")
    assert web.get("/api/download/csv", params={"session_id": "web", "nodeId": "1"}).status_code == 404


def test_saved_workflows(web):
    saved = web.post("/api/workflows", json={"name": "My ../ flow", "workflow": FLOW}).json()["id"]
    assert "/" not in saved and web.get(f"/api/workflows/{saved}").json()["name"] == "My ../ flow"
    assert saved in [w["id"] for w in web.get("/api/workflows").json()["workflows"]]
    assert web.get("/api/workflows/..%2f..%2fcontroller").status_code == 404
    assert web.delete(f"/api/workflows/{saved}").status_code == 200 and web.get(f"/api/workflows/{saved}").status_code == 404
    assert web.post("/api/workflows", json={"name": "x", "workflow": {}}).status_code == 400


def test_autosave_keeps_the_last_ten(web):
    from app.paths import AUTOSAVE_DIR
    for i in range(13):
        web.post("/api/autosave", json={**FLOW, "workflow_name": f"w{i}"})
    assert len(os.listdir(AUTOSAVE_DIR)) == 10


def wait_for_run(web, job_id):
    for _ in range(100):
        run = next(r for r in web.get("/api/controller/queue").json() if r["id"] == job_id)
        if run["status"] != "Running":
            return run
        time.sleep(.05)
    raise AssertionError("still running")


def test_schedules(web):
    flow = web.post("/api/workflows", json={"name": "Nightly", "workflow": FLOW}).json()["id"]
    body = {"workflow_id": flow, "cron_expr": "0 9 * * 1-5", "timezone": "Asia/Kolkata"}
    made = web.post("/api/controller/schedules", json=body).json()
    assert made["next_run_at"].startswith(("T03:30:00Z", "T03:30:00+00:00"), 10)
    assert web.patch(f"/api/controller/schedules/{made['id']}", json={"enabled": False}).json()["next_run_at"] is None
    for wrong in ({"cron_expr": "0 9 * *"}, {"cron_expr": "99 9 * * *"}, {"timezone": "Mars/Base"}, {"cron_expr": "0 9 * * 8"}):
        assert web.post("/api/controller/schedules", json={**body, **wrong}).status_code == 400, wrong
    assert web.post("/api/controller/schedules", json={**body, "workflow_id": "ghost"}).status_code == 404
    assert len(web.get("/api/controller/schedules").json()) == 1

    good = wait_for_run(web, web.post(f"/api/controller/jobs/trigger/{flow}").json()["job_id"])
    assert good["status"] == "Success" and good["started_at"].endswith(("Z", "+00:00")) and "Finished" in good["log_output"]
    broken = {"nodes": [{"id": "1", "type": "fileInput", "data": {"parameters": {"filePath": "gone.csv"}}}], "edges": []}
    web.post("/api/workflows", json={"name": "Broken", "workflow": broken})
    bad = wait_for_run(web, web.post("/api/controller/jobs/trigger/Broken").json()["job_id"])
    assert bad["status"] == "Failed" and "gone.csv" in bad["log_output"]
    assert web.delete(f"/api/controller/schedules/{made['id']}").status_code == 200


def test_a_schedule_really_fires(web):
    from datetime import datetime, timedelta

    from sqlmodel import Session

    from app.controller.service import controller
    from app.database import engine
    from app.models.controller import WorkflowSchedule
    web.post("/api/workflows", json={"name": "Tick", "workflow": FLOW})
    # Once a year, so that only the time set below fires it. Every minute could fire again if the test crosses into a new minute.
    made = web.post("/api/controller/schedules", json={"workflow_id": "Tick", "cron_expr": "0 0 1 1 *"}).json()
    controller.scheduler.modify_job(f"sched_{made['id']}", next_run_time=datetime.now().astimezone() + timedelta(seconds=.3))
    runs = []
    for _ in range(200):
        runs = [r["status"] for r in web.get("/api/controller/queue").json() if r["schedule_id"] == made["id"]]
        if runs and not {"Running", "Queued"} & set(runs):
            break
        time.sleep(.05)
    assert runs == ["Success"]
    with Session(engine) as session:
        assert session.get(WorkflowSchedule, made["id"]).last_run_at is not None
    web.delete(f"/api/controller/schedules/{made['id']}")


@pytest.mark.parametrize("cron, days", [("0 9 * * 0", [6]), ("0 9 * * 7", [6]), ("0 9 * * 1-5", [0, 1, 2, 3, 4]), ("0 9 * * 5-7", [4, 5, 6]), ("0 9 * * sun,tue", [1, 6]), ("0 9 * * */2", [1, 3, 5, 6])])
def test_weekdays_follow_standard_cron(cron, days):
    from datetime import datetime, timedelta, timezone

    from app.controller.cron import make_trigger
    trigger, now, found = make_trigger(cron, "UTC"), datetime(2026, 1, 1, tzinfo=timezone.utc), set()
    for _ in range(14):
        now = trigger.get_next_fire_time(None, now)
        found.add(now.weekday())
        now += timedelta(minutes=1)
    assert sorted(found) == days


def test_the_assistant_never_sees_secrets():
    from app.routers.assistant import ChatRequest, build_prompt
    node = {"id": "1", "type": "databaseInput", "data": {"parameters": {"db_password": "hunter2", "db_uri": "postgresql://u:hunter2@h/d", "query": "SELECT 1"}}}
    prompt = build_prompt(ChatRequest(message="hi", nodes=[node]))
    assert "hunter2" not in prompt and "SELECT 1" in prompt


def test_google_key_files(web):
    send = lambda body: web.post("/api/google/auth/setup", files={"file": ("k.json", body)})
    assert send(b"nope").status_code == 400 and send(json.dumps({"web": {}}).encode()).status_code == 400
    assert web.get("/api/google/auth/status").json()["status"] == "needs_setup"
    key = {"type": "service_account", "private_key": "x", "client_email": "bot@example.iam"}
    assert send(json.dumps(key).encode()).json()["method"] == "service_account"
    assert web.get("/api/google/auth/status").json()["email"] == "bot@example.iam"
    web.post("/api/google/auth/logout")
    assert web.get("/api/google/auth/status").json()["status"] == "needs_setup"


@pytest.mark.parametrize("name", [f for f in (os.listdir(EXAMPLES_DIR) if os.path.isdir(EXAMPLES_DIR) else []) if f.endswith(".json")])
def test_every_example_runs(name):
    from app.engine import execute_pipeline
    with open(os.path.join(EXAMPLES_DIR, name), encoding="utf-8") as handle:
        flow = json.load(handle)
    assert flow["name"] and flow["description"]
    out = execute_pipeline({**flow, "session_id": name})
    assert out["status"] == "success", "\n".join(out["global_logs"])


def test_charts_work_offline(web):
    assert len(web.get("/api/assets/plotly.min.js").content) > 1_000_000
