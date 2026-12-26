"""
Starts Loomflow on Linux: runs the engine, opens the browser and shows a small window to open or quit it.

    loomflow                start Loomflow, or open it if it is already running
    loomflow --background   start it without a window or browser, for a server or for schedules
    loomflow --quit         stop the running Loomflow and wait until it has stopped

Without a screen it runs in the terminal until you press Ctrl+C.
"""
import fcntl
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.abspath(os.environ.get("LOOMFLOW_DATA_DIR") or os.path.join(
    os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "loomflow"))
LOG = os.path.join(DATA_DIR, "loomflow.log")
asked = set()  # What other starts of this program asked for, by signal: "open" or "quit".


def free_port() -> int:
    wanted = os.environ.get("PORT", "")
    wanted = int(wanted) if wanted.isdigit() and 0 < int(wanted) < 65536 else 8000
    for port in range(wanted, min(wanted + 200, 65536)):
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return wanted


def show(target: str) -> None:
    if shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", target], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    else:
        print(f"Open {target}", flush=True)


class Engine:
    def __init__(self) -> None:
        port = free_port()
        self.address = f"http://localhost:{port}"
        self.health = f"http://127.0.0.1:{port}/api/health"
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
        # Another Python on this computer must not mix its packages into this one, and the program folder is read-only.
        env.update(PORT=str(port), LOOMFLOW_DATA_DIR=DATA_DIR, PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
        self.process = subprocess.Popen([os.path.join(HERE, "python", "bin", "python3"), "-s", "desktop.py"],
                                        cwd=os.path.join(HERE, "app", "backend"), env=env, stdin=subprocess.PIPE)
        self.ready = False

    def check(self) -> bool:
        """True once the engine answers. Raises when it has ended."""
        if self.process.poll() is not None:
            raise RuntimeError(f"Loomflow {'stopped unexpectedly' if self.ready else 'could not start'}.\n\n{log_tail()}\n\nThe full log is in {LOG}")
        if not self.ready:
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.health, timeout=1):
                    self.ready = True
            except OSError:
                pass
        return self.ready

    def stop(self) -> None:
        """Closing its input asks the engine to stop. It is ended if it does not."""
        self.process.stdin.close()
        try:
            self.process.wait(8)
        except subprocess.TimeoutExpired:
            os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait()


def log_tail() -> str:
    try:
        with open(LOG, encoding="utf-8", errors="replace") as handle:
            return "".join(handle.readlines()[-6:]).strip()
    except OSError:
        return "There is no log."


def run_in_terminal(engine: Engine, quiet: bool) -> None:
    told = False
    while "quit" not in asked:
        if engine.check() and not told:
            told = True
            print(f"Loomflow is running at {engine.address}" + ("" if quiet else "\nPress Ctrl+C to stop it."), flush=True)
        if "open" in asked:
            asked.discard("open")
            show(engine.address)
        time.sleep(0.25)


def run_in_window(engine: Engine, tk) -> None:
    from tkinter import messagebox

    ink, soft, blue = "#1e293b", "#64748b", "#2563eb"
    root = tk.Tk(className="Loomflow")
    root.title("Loomflow")
    root.configure(bg="white", padx=28, pady=22)
    root.resizable(False, False)
    icon = tk.PhotoImage(file=os.path.join(HERE, "loomflow.png"))
    root.iconphoto(True, icon)
    logo = icon.subsample(8)
    tk.Label(root, image=logo, bg="white").pack()
    title = tk.Label(root, text="Starting Loomflow", bg="white", fg=ink, font=("sans-serif", 14, "bold"))
    title.pack(pady=(12, 2))
    note = tk.Label(root, text="The first start takes a little longer.", bg="white", fg=soft, font=("sans-serif", 10))
    note.pack()
    row = tk.Frame(root, bg="white")
    row.pack(pady=(18, 0))
    buttons = []
    for text, act, main in (("Open Loomflow", lambda: show(engine.address), True), ("My files", lambda: show(DATA_DIR), False),
                            ("Log", lambda: show(LOG), False), ("Quit", lambda: asked.add("quit"), False)):
        look = dict(bg=blue, fg="white", activebackground="#1d4ed8", activeforeground="white") if main else dict(bg="#f1f5f9", fg=ink, activebackground="#e2e8f0", activeforeground=ink)
        button = tk.Button(row, text=text, command=act, relief="flat", bd=0, highlightthickness=0, padx=14, pady=7, font=("sans-serif", 10), disabledforeground="#cbd5e1", **look)
        button.pack(side="left", padx=4)
        buttons.append(button)
    buttons[0].configure(state="disabled")
    root.protocol("WM_DELETE_WINDOW", lambda: asked.add("quit"))

    def tick() -> None:
        if "quit" in asked:
            root.destroy()
            return
        was_ready = engine.ready
        try:
            engine.check()
        except RuntimeError as exc:
            messagebox.showerror("Loomflow", str(exc))
            root.failed = True
            root.destroy()
            return
        if engine.ready and not was_ready:
            title.configure(text="Loomflow is running")
            note.configure(text=f"{engine.address}\nClosing this window stops Loomflow.")
            buttons[0].configure(state="normal")
            show(engine.address)
        if engine.ready and "open" in asked:
            asked.discard("open")
            show(engine.address)
        root.after(250, tick)

    root.failed = False
    tick()
    if not root.failed:
        try:
            root.mainloop()
        except KeyboardInterrupt:
            pass
    if root.failed:
        sys.exit(1)


def tell_running(what: str) -> bool:
    """Pass a request on to the Loomflow that is running. False if there is none."""
    try:
        with open(os.path.join(DATA_DIR, "running.pid"), "r+", encoding="ascii") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return False
            except BlockingIOError:
                pid = int(handle.read() or 0)
            if pid and what != "nothing":
                os.kill(pid, signal.SIGTERM if what == "quit" else signal.SIGUSR1)
            if what == "quit":
                for _ in range(100):
                    try:
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        return True
                    except BlockingIOError:
                        time.sleep(0.2)
                sys.exit("Loomflow is still running.")
            return True
    except FileNotFoundError:
        return False


def main() -> None:
    if set(sys.argv[1:]) - {"--background", "--quit"}:
        print(__doc__.strip())
        sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
    background = "--background" in sys.argv
    if "--quit" in sys.argv:
        tell_running("quit")
        return
    if tell_running("open" if not background else "nothing"):
        return

    signal.signal(signal.SIGTERM, lambda *_: asked.add("quit"))
    signal.signal(signal.SIGUSR1, lambda *_: asked.add("open"))
    os.makedirs(DATA_DIR, exist_ok=True)
    lock = open(os.path.join(DATA_DIR, "running.pid"), "a+", encoding="ascii")
    fcntl.flock(lock, fcntl.LOCK_EX)
    lock.truncate(0)
    lock.write(str(os.getpid()))
    lock.flush()

    engine = Engine()
    try:
        if not background and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            try:
                import tkinter
                tkinter.Tk().destroy()
            except Exception:  # No usable screen after all, for example over SSH.
                run_in_terminal(engine, False)
            else:
                run_in_window(engine, tkinter)
        else:
            run_in_terminal(engine, background)
    except KeyboardInterrupt:
        pass
    except RuntimeError as exc:
        sys.exit(str(exc))
    finally:
        engine.stop()


if __name__ == "__main__":
    main()
