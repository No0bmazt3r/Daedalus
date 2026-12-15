"""Daedalus as a desktop app: one process, a native window, uvicorn inside.

    python desktop/launcher.py     # from a checkout, after `pnpm build`
    Daedalus.exe / /opt/daedalus/daedalus   # frozen by PyInstaller

The window is pywebview (WebView2 on Windows, WebKitGTK on Linux) pointed at
the same FastAPI app `./daedalus.sh start` serves, on 127.0.0.1 only. A random
token per launch locks the API to this window (`app/system/session_guard.py`);
MainUI keeps using its own rig tokens on /api/ingest. Closing the window quits.

Everything the app writes lives in the per-user data folder, never next to the
program, so an install folder can be read-only and an uninstall keeps the data.
"""

from __future__ import annotations

import json
import multiprocessing
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
from pathlib import Path

APP = "Daedalus"
DEFAULT_PORT = 8765                 # not 8000, so a dev server can run beside it
FROZEN = getattr(sys, "frozen", False)
# PyInstaller unpacks into _MEIPASS; a checkout runs from desktop/.
BUNDLE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def user_dir() -> Path:
    """%LOCALAPPDATA%\\Daedalus, ~/Library/Application Support/Daedalus or ~/.local/share/daedalus."""
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / APP
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / APP.lower()


def settings(root: Path) -> dict:
    # ponytail: port lives in desktop.json, edited by hand; a Settings field when someone asks.
    root.mkdir(parents=True, exist_ok=True)
    path = root / "desktop.json"
    if not path.exists():
        path.write_text(json.dumps({"port": DEFAULT_PORT}, indent=2) + "\n")
    return {"port": DEFAULT_PORT, **json.loads(path.read_text())}


def prepare(root: Path, token: str) -> None:
    """Point every store at the user folder. Must run before `app` is imported."""
    data, logs, config = root / "data", root / "logs", root / "config"
    for d in (data, logs, config):
        d.mkdir(parents=True, exist_ok=True)
    os.environ.update({
        "DAEDALUS_DATA_DIR": str(data),
        "DAEDALUS_LOG_DIR": str(logs),
        "DAEDALUS_CONFIG_DIR": str(config),
        "DAEDALUS_PREFS_DB": str(data / "prefs.db"),
        "DAEDALUS_CHAT_DB": str(data / "sqlite" / "chat.db"),
        "DAEDALUS_CORPUS_DB": str(data / "sqlite" / "corpus.db"),
        "DAEDALUS_STATIC_DIR": str(BUNDLE / "frontend" / "dist"),
        "DAEDALUS_SESSION_TOKEN": token,
    })
    # A fresh install starts with an empty graph. Without this file the backend
    # falls back to the seed copy shipped in the code, which is one rig's graph.
    graph = config / "knowledge_graph.yaml"
    if not graph.exists():
        graph.write_text("nodes: []\nedges: []\n")


def port_owner(port: int) -> str | None:
    """None if the port is free, 'daedalus' if one already answers there, else 'other'."""
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
            return None
        except OSError:
            pass
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as r:
            return "daedalus" if json.load(r).get("status") == "ok" else "other"
    except Exception:  # noqa: BLE001 — anything but a Daedalus answer means "someone else"
        return "other"


def hide_consoles() -> None:
    """Windowed Windows apps flash a console for every child process (nvidia-smi,
    MCP servers…). One default here covers every caller in the backend."""
    if sys.platform != "win32":
        return
    original = subprocess.Popen.__init__

    def init(self, *args, **kwargs):  # noqa: ANN001, ANN002, ANN003
        kwargs.setdefault("creationflags", subprocess.CREATE_NO_WINDOW)
        original(self, *args, **kwargs)

    subprocess.Popen.__init__ = init


def message_page(title: str, body: str) -> str:
    return (
        "<body style='background:#111;color:#ddd;font:15px system-ui;padding:40px'>"
        f"<h2 style='color:#4ade80'>{title}</h2><p style='white-space:pre-wrap'>{body}</p></body>"
    )


STARTING = message_page("Starting Daedalus…", "Opening the databases. This takes a few seconds.")


def headless() -> None:
    """`--headless`: the server alone, for debugging a build with no window (or no GUI)."""
    root = user_dir()
    port = int(settings(root)["port"])
    token = secrets.token_urlsafe(32)
    prepare(root, token)
    if sys.stdout is None:                     # the windowed Windows exe has no console
        sys.stdout = sys.stderr = open(root / "logs" / "desktop.log", "a", buffering=1, encoding="utf-8")  # noqa: SIM115
    print(f"open http://127.0.0.1:{port}/?t={token}", flush=True)
    import uvicorn  # noqa: PLC0415

    from app.main import app  # noqa: PLC0415

    uvicorn.run(app, host="127.0.0.1", port=port, log_config=None)


def main() -> None:
    import webview  # noqa: PLC0415 — after freeze_support, before nothing else matters

    root = user_dir()
    root.mkdir(parents=True, exist_ok=True)
    log_path = root / "logs" / "desktop.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    # A windowed exe has no stdout/stderr (they are None), and uvicorn's logging
    # writes to them; a file keeps the output and stops that crash.
    sys.stdout = sys.stderr = open(log_path, "a", buffering=1, encoding="utf-8")  # noqa: SIM115
    print(f"\n── {time.strftime('%Y-%m-%d %H:%M:%S')} launch ──")

    port = int(settings(root)["port"])
    owner = port_owner(port)
    if owner:
        text = (f"Daedalus is already running on port {port}. Use the window that is already open."
                if owner == "daedalus" else
                f"Port {port} is used by another program.\nChange \"port\" in\n{root / 'desktop.json'}\n"
                "and point MainUI's Daedalus URL at the same port.")
        webview.create_window(APP, html=message_page("Daedalus can't start", text), width=560, height=300)
        webview.start()
        return

    token = secrets.token_urlsafe(32)
    prepare(root, token)
    hide_consoles()
    window = webview.create_window(APP, html=STARTING, width=1400, height=900, min_size=(900, 600))
    holder: dict = {}

    def serve() -> None:
        try:
            import uvicorn  # noqa: PLC0415

            from app.main import app  # noqa: PLC0415 — reads the env set by prepare()

            server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None))
            holder["server"] = server
            server.run()
        except BaseException:  # noqa: BLE001 — shown in the window, not lost
            holder["error"] = traceback.format_exc()
            print(holder["error"])

    def boot() -> None:
        threading.Thread(target=serve, daemon=True).start()
        deadline = time.time() + 180               # first launch builds every database
        while time.time() < deadline and "error" not in holder:
            if getattr(holder.get("server"), "started", False):
                window.load_url(f"http://127.0.0.1:{port}/?t={token}")
                return
            time.sleep(0.25)
        why = holder.get("error", "The server did not start within 3 minutes.")
        window.load_html(message_page("Daedalus failed to start", f"{why}\n\nFull log: {log_path}"))

    webview.start(boot, private_mode=True)
    # The window is closed: stop the server so the databases close cleanly.
    if "server" in holder:
        holder["server"].should_exit = True
        time.sleep(1)


if __name__ == "__main__":
    multiprocessing.freeze_support()              # frozen children must not re-run main()
    if not FROZEN:
        sys.path.insert(0, str(BUNDLE / "backend"))
    headless() if "--headless" in sys.argv else main()
