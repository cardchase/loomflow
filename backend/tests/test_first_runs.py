"""Workflows that start together right after Loomflow does, such as two schedules at 9:00."""
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).parent.parent
SCRIPT = """
import glob, json, os, tempfile
from concurrent.futures import ThreadPoolExecutor
os.environ["LOOMFLOW_DATA_DIR"] = tempfile.mkdtemp()
from app.engine import execute_pipeline
from app.paths import ensure_dirs
ensure_dirs()
def go(path):
    with open(path, encoding="utf-8") as handle:
        reply = execute_pipeline({**json.load(handle), "session_id": os.path.basename(path)})
    return [f"{os.path.basename(path)} {n}: {reply['results'][n]['error']}" for n in reply["failed_nodes"]]
files = sorted(glob.glob("examples/*.json"))
with ThreadPoolExecutor(len(files)) as pool:
    problems = sum(pool.map(go, files), [])
raise SystemExit("\\n".join(problems) or 0)
"""


def test_all_examples_at_once_in_a_new_process():
    done = subprocess.run([sys.executable, "-c", SCRIPT], cwd=BACKEND, capture_output=True, text=True, timeout=180)
    assert done.returncode == 0, done.stderr[-2000:]
