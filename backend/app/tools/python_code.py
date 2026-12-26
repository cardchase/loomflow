import io
import os
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Dict

import polars as pl

from app.paths import UPLOAD_DIR
from app.tools.base import BaseNode, CancelledError

DEFAULT_CODE = '''# `df` is the incoming data as a Polars DataFrame, or None if nothing is connected.
# `pl` is Polars. Put your result in `df_out`. Anything you print() appears in the logs.

df_out = df

# Add a column:
# df_out = df.with_columns((pl.col("price") * 1.2).alias("price_with_tax"))

# Prefer pandas?
# pdf = df.to_pandas()
# df_out = pl.from_pandas(pdf)
'''

RUNNER = '''import sys, traceback
import polars as pl

source, input_path, output_path = open(sys.argv[1], encoding="utf-8").read(), sys.argv[2], sys.argv[3]
scope = {"__name__": "__main__", "pl": pl, "df": pl.read_ipc(input_path) if input_path else None, "UPLOADS": sys.argv[4]}
try:
    exec(compile(source, "script", "exec"), scope)
except SyntaxError as exc:
    sys.exit(f"Line {exc.lineno}: {exc.msg}")
except SystemExit:
    raise
except BaseException as exc:
    lines = [f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename == "script"]
    sys.exit(f"Line {lines[-1]}: {type(exc).__name__}: {exc}" if lines else f"{type(exc).__name__}: {exc}")

out = scope.get("df_out")
if out is None:
    out = scope["df"] if scope["df"] is not None else pl.DataFrame()
if isinstance(out, pl.LazyFrame):
    out = out.collect()
elif isinstance(out, pl.Series):
    out = out.to_frame()
elif type(out).__module__.startswith("pandas"):
    out = pl.from_pandas(out)
elif isinstance(out, (list, dict)):
    out = pl.DataFrame(out)
if not isinstance(out, pl.DataFrame):
    sys.exit(f"df_out must be a DataFrame, but it is {type(out).__name__}.")
out.write_ipc(output_path)
'''


class PythonCodeNode(BaseNode):
    MANIFEST = {
        "id": "python_code",
        "name": "Python Code",
        "category": "developer",
        "icon": "Code",
        "description": "Run your own Python on the data. The script runs in a separate process with your permissions.",
        "inputs": [{"id": "input", "label": "Input", "optional": True}],
        "ui_schema": [
            {"field": "code", "type": "code", "language": "python", "label": "Python Script", "default": DEFAULT_CODE},
            {"field": "timeout", "type": "number", "label": "Stop After (seconds)", "default": 300, "min": 1},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = inputs.get("input")
        code = str(self.param("code", ""))
        if not code.strip():
            return df if df is not None else pl.DataFrame()
        limit = self.number("timeout", 300, minimum=1)
        with tempfile.TemporaryDirectory() as folder:
            paths = {n: os.path.join(folder, n) for n in ("script.py", "runner.py", "in.arrow", "out.arrow")}
            for name, text in (("script.py", code), ("runner.py", RUNNER)):
                with open(paths[name], "w", encoding="utf-8") as handle:
                    handle.write(text)
            if df is not None:
                df.write_ipc(paths["in.arrow"])
            process = subprocess.Popen(
                [sys.executable, "-u", paths["runner.py"], paths["script.py"], paths["in.arrow"] if df is not None else "", paths["out.arrow"], UPLOAD_DIR],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=folder, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            output: Dict[str, bytes] = {}
            # Both pipes are drained while the script runs, or a chatty script would block forever.
            readers = [threading.Thread(target=lambda n=n, p=p: output.__setitem__(n, p.read()), daemon=True)
                       for n, p in (("out", process.stdout), ("err", process.stderr))]
            for reader in readers:
                reader.start()
            started = time.time()
            while process.poll() is None:
                if self.is_cancelled() or time.time() - started > limit:
                    process.kill()
                    process.wait()
                    if self.is_cancelled():
                        raise CancelledError("Stopped.")
                    raise RuntimeError(f"The script was stopped after {limit:g} seconds. Raise the limit if it needs longer.")
                time.sleep(0.05)
            for reader in readers:
                reader.join(5)
            printed = output.get("out", b"").decode("utf-8", "replace").rstrip()
            errors = output.get("err", b"").decode("utf-8", "replace").strip()
            for line in printed.splitlines()[-500:]:
                self.log(line)
            if process.returncode != 0:
                raise RuntimeError(errors.splitlines()[-1] if errors else f"The script ended with code {process.returncode}.")
            for line in errors.splitlines()[-50:]:
                self.log(line)
            with open(paths["out.arrow"], "rb") as handle:
                return pl.read_ipc(io.BytesIO(handle.read()))
