"""Another website that is open in the same browser must not be able to use Loomflow."""
import os
import stat

import pytest
from fastapi.testclient import TestClient

from app import workflows
from app.main import app
from app.paths import WORKFLOW_DIR


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_requests_from_other_websites_are_refused(client):
    for site in ("cross-site", "same-site"):
        assert client.get("/api/workflows", headers={"Sec-Fetch-Site": site}).status_code == 403
        assert client.get("/api/workflows", headers={"Sec-Fetch-Site": site, "Referer": "https://evil.example/"}).status_code == 403
    assert client.get("/api/workflows", headers={"Origin": "https://evil.example"}).status_code == 403
    for fine in ({}, {"Sec-Fetch-Site": "same-origin"}, {"Sec-Fetch-Site": "none"}, {"Sec-Fetch-Site": "cross-site", "Referer": "http://localhost:5173/"},
                 {"Sec-Fetch-Site": "same-site", "Origin": "http://localhost:5173"}):
        assert client.get("/api/workflows", headers=fine).status_code == 200
    # A chart in its sealed frame, and a link to Loomflow on another page, still work.
    assert client.get("/api/assets/plotly.min.js", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200
    assert client.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200


def test_pages_cannot_be_framed(client):
    headers = client.get("/api/health").headers
    assert headers["X-Frame-Options"] == "SAMEORIGIN" and headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.skipif(os.name != "posix", reason="Windows keeps the rights of the folder")
def test_saved_workflows_are_private():
    path = os.path.join(WORKFLOW_DIR, workflows.save("Private one", {"nodes": []}) + ".json")
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
