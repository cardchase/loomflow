"""
Checks a finished Loomflow.exe the way a person would use it: start it, run workflows, quit it.
    python smoke_test.py "C:\\...\\Loomflow.exe" [command ...]
Any command given after the program is run while Loomflow is open.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

EXE = os.path.abspath(sys.argv[1])
HOME = os.path.dirname(EXE)
PORT = 8123
BASE = f"http://127.0.0.1:{PORT}"
DATA = os.environ.get("LOOMFLOW_DATA_DIR") or os.path.join(os.environ["LOCALAPPDATA"], "Loomflow")


def call(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(BASE + path, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as reply:
        return json.loads(reply.read())


def is_up():
    try:
        return call("/api/health")["status"] == "active"
    except (urllib.error.URLError, OSError):
        return False


def powershell(script):
    script = "[Console]::OutputEncoding = [Text.Encoding]::UTF8; " + script
    out = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, encoding="utf-8", check=True).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]


def engines():
    folder = HOME.replace("'", "''")
    return powershell(f"Get-Process python -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -and $_.Path.StartsWith('{folder}\\') }} | ForEach-Object Id")


def show_log():
    path = os.path.join(DATA, "loomflow.log")
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as handle:
            print("--- loomflow.log\n" + handle.read()[-6000:])


def run_flow(name, flow):
    result = call("/api/execute", {**flow, "session_id": name})
    assert result["status"] == "success", f"{name}: " + "\n".join(result["global_logs"])
    print(f"ran {name}")


def check():
    began = time.time()
    app = subprocess.Popen([EXE], env={**os.environ, "PORT": str(PORT)})
    while not is_up():
        assert app.poll() is None, "Loomflow.exe ended early"
        assert time.time() - began < 180, "Loomflow did not start in three minutes"
        time.sleep(0.5)
    print(f"started in {time.time() - began:.1f} s")

    with urllib.request.urlopen(BASE + "/") as page:
        assert b"<div id=\"root\">" in page.read(), "the interface is missing"

    for example in call("/api/examples")["examples"]:
        run_flow(example["name"], call(f"/api/examples/{example['id']}"))

    defaults = {tool["id"]: tool["defaultParams"] for tool in call("/api/tools")["tools"]}
    result = os.path.join(DATA, "outputs", "smoke.xlsx")
    node = lambda i, kind, **params: {"id": f"n{i}", "type": kind, "position": {"x": 0, "y": 0}, "data": {"label": kind, "parameters": {**defaults[kind], **params}}}
    run_flow("Python and Excel", {
        "nodes": [node(1, "textInput", textContent="a,b\n1,2\n3,4"),
                  node(2, "python_code", code="import sys, tkinter, xgboost\nprint(sys.executable)\ndf_out = df.with_columns((pl.col('a') * 10).alias('c'))"),
                  node(3, "fileOutput", outputPath="smoke.xlsx", outputFormat="xlsx")],
        "edges": [{"id": f"e{i}", "source": f"n{i}", "sourceHandle": "output", "target": f"n{i + 1}", "targetHandle": "input"} for i in (1, 2)]})
    assert os.path.getsize(result) > 0, "the file was not written to the data folder"
    os.remove(result)

    # Files from this computer's own C++ installation would hide that the program lacks them.
    loaded = powershell(f"Get-Process -Id {','.join(engines())} | ForEach-Object {{ $_.Modules.FileName }}")
    outside = [m for m in loaded if os.path.basename(m).lower().startswith(("vcruntime", "msvcp", "vcomp", "concrt")) and not m.lower().startswith(HOME.lower())]
    assert not outside, f"loaded from outside the program folder: {outside}"
    print(f"{len(loaded)} libraries loaded, C++ ones all from the program folder")

    if sys.argv[2:]:
        subprocess.run(sys.argv[2:], check=True, env={**os.environ, "LOOMFLOW_URL": BASE})

    before = engines()
    subprocess.run([EXE], check=True, timeout=30)
    assert engines() == before and app.poll() is None, "a second start must only open the browser"

    subprocess.run([EXE, "--quit"], check=True, timeout=40)
    assert app.wait(10) == 0 and not is_up() and not engines(), "Loomflow did not stop"
    with open(os.path.join(DATA, "loomflow.log"), encoding="utf-8") as handle:
        assert "Application shutdown complete" in handle.read(), "the engine was ended instead of stopping by itself"
    subprocess.run([EXE, "--quit"], check=True, timeout=10)
    print("quit cleanly")


if __name__ == "__main__":
    try:
        check()
    except BaseException:
        show_log()
        raise
