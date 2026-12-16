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

import hashlib
import json
import multiprocessing
import os
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from pathlib import Path

APP = "Daedalus"
DEFAULT_PORT = 8765                 # not 8000, so a dev server can run beside it
MIN_SPLASH_S = 4.0                  # the splash's rings take ~1.8 s to draw in; never cut them short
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


DEFAULTS = {"port": DEFAULT_PORT, "check_updates": True, "skip_version": ""}


def settings(root: Path) -> dict:
    # ponytail: port is edited by hand in desktop.json; check_updates by Settings → General.
    root.mkdir(parents=True, exist_ok=True)
    path = root / "desktop.json"
    if not path.exists():
        path.write_text(json.dumps(DEFAULTS, indent=2) + "\n")
    return {**DEFAULTS, **json.loads(path.read_text())}


def save_setting(root: Path, key: str, value: object) -> None:
    path = root / "desktop.json"
    path.write_text(json.dumps({**settings(root), key: value}, indent=2) + "\n")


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


# ── theme: the splash and the Windows title bar wear the last-used theme ──────

# Daylight, the default theme (DEFAULT_THEME_ID in frontend/src/lib/themes.ts).
DAYLIGHT = {"bg": "#f0ebe3", "border": "#d4cdc2", "primary": "#c47d5a",
            "text": "#5a5248", "textMuted": "#8a8278"}
HEX = "0123456789abcdefABCDEF"


def is_hex(v: object) -> bool:
    return isinstance(v, str) and len(v) == 7 and v[0] == "#" and all(c in HEX for c in v[1:])


def saved_colors(root: Path) -> dict:
    """The saved theme's colours, read straight from prefs.db (before the backend
    is up). Anything missing or odd falls back to Daylight."""
    try:
        with sqlite3.connect(f"file:{root / 'data' / 'prefs.db'}?mode=ro", uri=True) as db:
            row = db.execute("SELECT value FROM user_prefs WHERE user_id='local' AND key='theme'").fetchone()
        colors = json.loads(row[0]).get("colors", {}) if row else {}
    except Exception:  # noqa: BLE001 — no db yet, old schema, bad JSON: all mean "default"
        colors = {}
    return {k: colors[k] if is_hex(colors.get(k)) else v for k, v in DAYLIGHT.items()}


def splash(colors: dict) -> str:
    # Only exact #rrggbb values reach the CSS (is_hex), so nothing can be injected.
    css = (f":root{{--bg:{colors['bg']};--ring:{colors['primary']};--dim:{colors['border']};"
           f"--text:{colors['text']};--muted:{colors['textMuted']}}}")
    page = (BUNDLE / "desktop" / "splash.html").read_text(encoding="utf-8")
    return page.replace("</head>", f"<style>{css}</style>\n</head>", 1)


def window_handle() -> int:
    """This process's top-level window (Windows). Found through user32 rather
    than the WinForms object, which may only be touched on its own thread."""
    import ctypes  # noqa: PLC0415
    from ctypes import wintypes  # noqa: PLC0415

    found: list[int] = []
    pid = os.getpid()

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):  # noqa: ANN001
        owner = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and ctypes.windll.user32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True

    ctypes.windll.user32.EnumWindows(each, 0)
    return found[0] if found else 0


def paint_titlebar(bg: str, text: str, border: str) -> None:
    """Windows 11 (build 22000+): the title bar takes the theme's colours, over the
    accent colour Windows would otherwise paint it. Earlier Windows ignores it."""
    if sys.platform != "win32" or not all(map(is_hex, (bg, text, border))):
        return
    import ctypes  # noqa: PLC0415

    hwnd = window_handle()
    for attr, color in ((35, bg), (36, text), (34, border)):  # DWMWA_CAPTION/TEXT/BORDER_COLOR
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        ref = ctypes.c_int(r | g << 8 | b << 16)                 # COLORREF is 0x00BBGGRR
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(ref), 4)


# ── updates: this public repo's GitHub Releases ─────────────────────────────

RELEASES = "No0bmazt3r/Daedalus"   # the public repo the release workflow publishes to


def window_size(screen: tuple[int, int] | None) -> tuple[int, int]:
    """1400 × 900, or 85 % of a smaller screen, so the centred window never runs off it."""
    if not screen:
        return 1400, 900
    return min(1400, int(screen[0] * 0.85)), min(900, int(screen[1] * 0.85))


def primary_screen() -> tuple[int, int] | None:
    try:
        import webview  # noqa: PLC0415

        s = webview.screens[0]
        return s.width, s.height
    except Exception:  # noqa: BLE001 — no screen info: the default size
        return None


def version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.lstrip("v").split(".") if x.isdigit())


def fetch(url: str, timeout: float = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Daedalus-desktop",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 — fixed https URLs only
        return r.read()


def asset_name(version: str) -> str:
    return f"Daedalus-Setup-{version}.exe" if sys.platform == "win32" else f"daedalus_{version}_amd64.deb"


class Bridge:
    """What the page can ask the launcher for, as `window.pywebview.api.*`.
    Attributes are private: pywebview exposes every public attribute to JS."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._window = None
        self._latest: dict | None = None

    def theme(self, bg: str, text: str, border: str) -> None:
        paint_titlebar(bg, text, border)

    def update_settings(self) -> dict:
        return {"check": bool(settings(self._root)["check_updates"])}

    def set_check_updates(self, on: bool) -> None:
        save_setting(self._root, "check_updates", bool(on))

    def check_update(self) -> dict | None:
        """The newer release, or None (up to date, switched off, or offline)."""
        if not settings(self._root)["check_updates"]:
            return None
        from app.main import app  # noqa: PLC0415 — already imported by the server thread

        try:
            rel = json.loads(fetch(f"https://api.github.com/repos/{RELEASES}/releases/latest"))
        except Exception:  # noqa: BLE001 — offline or rate-limited: try again later
            return None
        version = str(rel.get("tag_name", "")).lstrip("v")
        if (not version or version_tuple(version) <= version_tuple(app.version)
                or version == settings(self._root)["skip_version"]):
            return None
        assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
        if asset_name(version) not in assets or "SHA256SUMS.txt" not in assets:
            return None                       # a release still uploading, or one for another OS
        self._latest = {"version": version, "assets": assets}
        return {
            "version": version,
            "current": app.version,
            "page": f"https://github.com/{RELEASES}/releases/tag/v{version}",
            "self_install": sys.platform == "win32",
            "command": f"sudo apt install ./{asset_name(version)}",
        }

    def skip_update(self, version: str) -> None:
        """Later: say nothing more about this version; the next one shows again.
        Kept here, not in the page: the window's storage is private per launch."""
        save_setting(self._root, "skip_version", str(version))

    def install_update(self) -> str:
        """Windows: download the installer, check it against SHA256SUMS.txt, run it
        silently and quit; it reinstalls in place, keeps the data and reopens the app.
        Returns an error message, or never returns (the app closes)."""
        if sys.platform != "win32" or not self._latest:
            return "No update to install."
        name, assets = asset_name(self._latest["version"]), self._latest["assets"]
        try:
            sums = dict(line.split()[::-1] for line in fetch(assets["SHA256SUMS.txt"]).decode().splitlines()
                        if len(line.split()) == 2)
            data = fetch(assets[name], timeout=600)
        except Exception as e:  # noqa: BLE001
            return f"The download failed: {e}"
        if hashlib.sha256(data).hexdigest() != sums.get(name):
            return "The download did not match its checksum, so it was not run."
        path = Path(tempfile.mkdtemp(prefix="daedalus-update-")) / name
        path.write_bytes(data)
        subprocess.Popen([str(path), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                          "/CLOSEAPPLICATIONS", "/MERGETASKS=!ollama", "/RELAUNCH=1"])
        self._window.destroy()
        return ""

    def open_page(self, url: str) -> None:
        if url.startswith(f"https://github.com/{RELEASES}/"):
            import webbrowser  # noqa: PLC0415

            webbrowser.open(url)


def uninstall_everything() -> None:
    """`daedalus --uninstall-everything` (Linux): the app, its data and Ollama,
    each after a yes. Windows does the same from Settings → Apps → Uninstall."""
    if sys.platform == "win32":
        unins = Path(sys.executable).parent / "unins000.exe"   # asks the same questions
        if unins.exists():
            subprocess.Popen([str(unins)])
        return

    def ask(q: str) -> bool:
        return input(f"{q} [y/N] ").strip().lower() in ("y", "yes")

    def run(*cmd: str) -> None:
        print("  $", " ".join(cmd))
        subprocess.run(cmd, check=False)

    root = user_dir()
    print("Removes Daedalus from this computer. Each part asks first.\n")
    if root.exists() and ask(f"Delete your Daedalus data ({root}): chats, readings, documents, tokens?"):
        shutil.rmtree(root)
        print("  deleted", root)
    if shutil.which("ollama") and ask("Uninstall Ollama and delete every downloaded model?"):
        run("sudo", "systemctl", "disable", "--now", "ollama")
        run("sudo", "rm", "-rf", "/etc/systemd/system/ollama.service", shutil.which("ollama") or "",
            "/usr/local/lib/ollama", "/usr/share/ollama", str(Path.home() / ".ollama"))
        run("sudo", "userdel", "ollama")
        run("sudo", "groupdel", "ollama")
    if ask("Uninstall the Daedalus app?"):
        run("sudo", "apt-get", "remove", "-y", "daedalus")
    print("\nDone.")


def message_page(title: str, body: str) -> str:
    return (
        "<body style='background:#111;color:#ddd;font:15px system-ui;padding:40px'>"
        f"<h2 style='color:#4ade80'>{title}</h2><p style='white-space:pre-wrap'>{body}</p></body>"
    )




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
    colors = saved_colors(root)
    bridge = Bridge(root)
    width, height = window_size(primary_screen())
    window = webview.create_window(APP, html=splash(colors), width=width, height=height,
                                   min_size=(min(900, width), min(600, height)),
                                   background_color=colors["bg"], js_api=bridge)
    bridge._window = window  # noqa: SLF001
    window.events.shown += lambda: paint_titlebar(colors["bg"], colors["text"], colors["border"])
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
        shown = time.time()
        threading.Thread(target=serve, daemon=True).start()
        deadline = time.time() + 180               # first launch builds every database
        while time.time() < deadline and "error" not in holder:
            if getattr(holder.get("server"), "started", False):
                time.sleep(max(0.0, MIN_SPLASH_S - (time.time() - shown)))   # a fast start still shows it
                window.evaluate_js("document.body.classList.add('done')")  # fade the splash out
                time.sleep(0.35)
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
    if "--uninstall-everything" in sys.argv:
        uninstall_everything()
    else:
        headless() if "--headless" in sys.argv else main()
