"""
Checks an installed Loomflow the way a person would use it: start it, run workflows, quit it.
    python smoke_test.py <Loomflow.exe, Loomflow.app/Contents/MacOS/Loomflow or loomflow> [command ...]
Any command given after the program is run while Loomflow is open.
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

EXE = os.path.abspath(sys.argv[1])
WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"
HOME = os.path.dirname(EXE)
PORT = 8123
BASE = f"http://127.0.0.1:{PORT}"
DATA = os.environ.get("LOOMFLOW_DATA_DIR") or (
    os.path.join(os.environ["LOCALAPPDATA"], "Loomflow") if WINDOWS else os.path.expanduser("~/Library/Application Support/Loomflow" if MAC else "~/.local/share/loomflow"))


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
    if not WINDOWS:
        return subprocess.run(["pgrep", "-f", "python3 -s desktop.py"], capture_output=True, text=True).stdout.split()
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
                  node(3, "fileOutput", outputPath="smoke.xlsx", outputFormat="excel")],
        "edges": [{"id": f"e{i}", "source": f"n{i}", "sourceHandle": "output", "target": f"n{i + 1}", "targetHandle": "input"} for i in (1, 2)]})
    assert os.path.getsize(result) > 0, "the file was not written to the data folder"
    os.remove(result)

    if WINDOWS:
        check_libraries()

    if sys.argv[2:]:
        subprocess.run(sys.argv[2:], check=True, env={**os.environ, "LOOMFLOW_URL": BASE})

    before = engines()
    subprocess.run(["open", EXE.split("/Contents/")[0]] if MAC else [EXE], check=True, timeout=30)
    time.sleep(3)
    assert engines() == before and app.poll() is None, "a second start must only open the browser"

    # A script that is still running must not keep Loomflow alive, or outlive it.
    slow = {"session_id": "slow", "edges": [], "nodes": [node(1, "python_code", code="import time\ntime.sleep(987)")]}
    threading.Thread(target=lambda: suppress_errors(call, "/api/execute", slow), daemon=True).start()
    time.sleep(3)
    assert call("/api/status?session_id=slow")["is_running"], "the slow script did not start"
    quit_app(app)
    assert app.wait(15) == 0 and not is_up() and not engines(), "Loomflow did not stop"
    if not WINDOWS:
        assert not subprocess.run(["pgrep", "-f", "runner.py"], capture_output=True).stdout, "a script is still running"
    with open(os.path.join(DATA, "loomflow.log"), encoding="utf-8") as handle:
        assert "Application shutdown complete" in handle.read(), "the engine was ended instead of stopping by itself"
    if not MAC:
        subprocess.run([EXE, "--quit"], check=True, timeout=10)
    print("quit cleanly")


def suppress_errors(work, *args):
    try:
        work(*args)
    except OSError:
        pass  # Loomflow was quit in the middle of the request, which is what this is for.


def quit_app(app):
    if MAC:
        app.send_signal(signal.SIGTERM)
    else:
        subprocess.run([EXE, "--quit"], check=True, timeout=40)


def check_libraries():
    # Files from this computer's own C++ installation would hide that the program lacks them. msvcp_win.dll is part of every Windows.
    loaded = powershell(f"Get-Process -Id {','.join(engines())} | ForEach-Object {{ $_.Modules.FileName }}")
    outside = [m for m in loaded if os.path.basename(m).lower().startswith(("vcruntime", "msvcp", "vcomp", "concrt")) and not m.lower().endswith("\\msvcp_win.dll") and not m.lower().startswith(HOME.lower())]
    assert not outside, f"loaded from outside the program folder: {outside}"
    print(f"{len(loaded)} libraries loaded, C++ ones all from the program folder")


if __name__ == "__main__":
    try:
        check()
    except BaseException:
        show_log()
        raise
