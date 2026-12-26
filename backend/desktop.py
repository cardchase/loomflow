"""
Starts Loomflow for the installed app on Windows, macOS and Linux, which has no console window. See packaging.

The app holds this program's standard input open. When that closes, because the app
was quit or has crashed, Loomflow finishes what it is sending and stops.
"""
import os
import signal
import sys
import threading

from app.paths import DATA_DIR

LOG = os.path.join(DATA_DIR, "loomflow.log")


def open_log() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(LOG):
        os.replace(LOG, LOG + ".old")
    sys.stdout = sys.stderr = open(LOG, "w", encoding="utf-8", buffering=1)


def take_stdin() -> int:
    """Keep the app's pipe to ourselves. A program we start would otherwise share it, and could wait on it forever."""
    pipe = os.dup(0)
    nothing = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nothing, 0)
    os.close(nothing)
    return pipe


def main() -> None:
    pipe = take_stdin()
    import uvicorn

    from run import log_config

    server = uvicorn.Server(uvicorn.Config(
        "app.main:app", host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8000)),
        log_config=log_config(), timeout_graceful_shutdown=3))

    def wait_for_close() -> None:
        while os.read(pipe, 1024):
            pass
        server.should_exit = True

    threading.Thread(target=wait_for_close, daemon=True).start()
    server.run()
    sys.stdout.flush()
    if os.name == "posix":
        # Scripts of the Python tool that are still running. On Windows the app ends them.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        os.killpg(0, signal.SIGTERM)
    os._exit(0)  # A workflow that is still running would otherwise keep Loomflow alive until it is done.


if __name__ == "__main__":
    if os.name == "posix" and os.getpgrp() != os.getpid():
        os.setsid()  # A group of its own, so that stopping it reaches everything it started and nothing else. The Mac app has made one already.
    open_log()
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
