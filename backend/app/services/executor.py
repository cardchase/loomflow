"""Runs a saved workflow without the canvas."""
import uuid
from typing import Any, Dict

from app import workflows
from app.cache import cache_manager
from app.engine import execute_pipeline


def run_pipeline_by_id(workflow_id: str) -> Dict[str, Any]:
    data = workflows.load(workflow_id)
    for node in data["nodes"]:
        # A scheduled run always works on fresh data.
        for settings in (node.get("parameters"), (node.get("data") or {}).get("parameters")):
            if isinstance(settings, dict):
                settings.pop("isCached", None)
    # Its own session, so it never mixes with an open tab.
    session_id = f"schedule-{uuid.uuid4().hex}"
    try:
        return execute_pipeline({**data, "session_id": session_id, "workflow_name": data.get("name") or workflow_id})
    finally:
        cache_manager.drop(session_id)
