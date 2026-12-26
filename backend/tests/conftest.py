"""Tests run in a throwaway data folder, so they never touch your own files, workflows or schedules."""
import os
import sys
import tempfile

import pytest

os.environ["LOOMFLOW_DATA_DIR"] = tempfile.mkdtemp(prefix="loomflow-tests-")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.paths import ensure_dirs  # noqa: E402
from app.registry import get_class, list_tools  # noqa: E402

ensure_dirs()
DEFAULTS = {t["id"]: t["defaultParams"] for t in list_tools(include_sandbox=True)}


@pytest.fixture
def run():
    """run("filter", {settings}, input=df) gives what the tool puts on its outputs. Logs are in run.logs."""
    def call(tool, params=None, **inputs):
        node = get_class(tool)("test-1", {**DEFAULTS[tool], **(params or {})})
        call.node = node
        try:
            return node.execute(inputs)
        finally:
            call.logs = "\n".join(node.logs)
    return call
