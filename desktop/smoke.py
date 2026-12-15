"""Does a built desktop app start? Run by the release workflow after each build.

    python desktop/smoke.py <path to the daedalus executable>

Starts it with `--headless` against an empty, throwaway data folder, then checks
what a fresh install must do: answer the liveness probe, serve the UI, lock the
API without the window's cookie, keep the rig link behind its own token, start
with an empty knowledge graph and, signed in with the launch token, open the
vector store (chromadb, which proves a trimmed bundle still works) and find every
store empty: no chats, logs, readings, documents or vectors. Exit code 0 = releasable. Stdlib only, so
it runs on the bare runner Python.
"""

from __future__ import annotations

import http.cookiejar
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8765"
EXPECT = {
    "/": 200,                  # the bundled frontend
    "/api/sessions": 401,      # session guard: no cookie, no API
    "/api/ingest/ping": 403,   # rig link: its own lock, unpaired on a fresh install
}
WHAT = {
    "/": "serves the bundled UI",
    "/api/sessions": "API locked without the window's cookie",
    "/api/ingest/ping": "rig link locked until paired",
}


def summary(exe: str, rows: list[tuple[str, bool]]) -> None:
    """A table on the workflow run's page (GITHUB_STEP_SUMMARY); nothing locally."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = [f"### Smoke test: `{exe}`", "| Check | Result |", "|:--|:--|"]
    lines += [f"| {what} | {'✅ passed' if ok else '❌ failed'} |" for what, ok in rows]
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n\n")


def status(path: str) -> int | None:
    try:
        with urllib.request.urlopen(BASE + path, timeout=5) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except OSError:
        return None


def main() -> int:
    exe = sys.argv[1]
    home = Path(tempfile.mkdtemp(prefix="daedalus-smoke-"))
    # user_dir() reads these: LOCALAPPDATA on Windows, XDG_DATA_HOME on Linux.
    env = {**os.environ, "LOCALAPPDATA": str(home), "XDG_DATA_HOME": str(home)}
    proc = subprocess.Popen([exe, "--headless"], env=env, stdout=subprocess.PIPE, text=True)
    url: list[str] = []

    def read_url() -> None:                     # "open http://127.0.0.1:8765/?t=<token>"
        for line in proc.stdout:
            print(line, end="")
            if line.startswith("open http") and not url:
                url.append(line.split()[1])

    threading.Thread(target=read_url, daemon=True).start()
    try:
        for _ in range(360):                       # 3 min: first start builds every database
            if proc.poll() is not None:
                summary(exe, [("starts and answers /api/health", False)])
                return fail(home, f"the app exited with code {proc.returncode} before answering")
            if status("/api/health") == 200:
                break
            time.sleep(0.5)
        else:
            summary(exe, [("starts and answers /api/health", False)])
            return fail(home, "no answer on /api/health within 3 minutes")

        got = {p: status(p) for p in EXPECT}
        graph = next(home.glob("*/config/knowledge_graph.yaml"), None)
        empty = graph is not None and graph.read_text().split() == ["nodes:", "[]", "edges:", "[]"]
        stores, why = signed_in_catalogue(url[0] if url else "")
        vector = why or vector_store_error(stores)
        # A fresh install ships no data: every chat, log, reading, document and
        # vector table has 0 rows (None = that database isn't created yet).
        stale = [f"{s['store']}.{t['name']}={t['rows']}" for s in stores
                 for t in s.get("tables", []) if t.get("rows") not in (0, None)]
        summary(exe, [("starts and answers /api/health", True),
                      *((f"{WHAT[p]} ({p} → {want})", got[p] == want) for p, want in EXPECT.items()),
                      ("fresh install has an empty knowledge graph", empty),
                      ("signed in: the vector store (chromadb) opens", vector == ""),
                      ("no stale data: every store is empty", not why and not stale)])
        wrong = {p: (got[p], want) for p, want in EXPECT.items() if got[p] != want}
        if wrong:
            return fail(home, "unexpected answers: " + ", ".join(
                f"{p} gave {g}, expected {want}" for p, (g, want) in wrong.items()))
        if not empty:
            return fail(home, f"a fresh install must start with an empty graph, found {graph}")
        if vector:
            return fail(home, f"the vector store did not open: {vector}")
        if stale:
            return fail(home, "a fresh install must be empty, found rows in: " + ", ".join(stale))
        print("smoke test passed:", ", ".join(f"{p} {w}" for p, w in EXPECT.items()),
              "+ empty graph + vector store + every store empty")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()


def signed_in_catalogue(url: str) -> tuple[list[dict], str]:
    """Trade the launch token for the window's cookie, as the window does, then
    read the store catalogue (every table's row count; it opens chromadb too).
    Returns (stores, '') or ([], why it failed)."""
    if "?t=" not in url:
        return [], "the app printed no sign-in URL"
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        opener.open(url, timeout=10).read()
        with opener.open(BASE + "/api/logs/catalogue", timeout=60) as r:
            stores = json.load(r)["stores"]
    except Exception as e:  # noqa: BLE001
        return [], f"catalogue request failed: {e}"
    return stores, ""


def vector_store_error(stores: list[dict]) -> str:
    """'' if chromadb opened, else why not."""
    vector = next((s for s in stores if s.get("store") == "vector"), None)
    if vector is None:
        return "no vector store in the catalogue"
    return "" if vector.get("available", True) and not vector.get("error") else str(vector.get("error") or vector)


def fail(home: Path, why: str) -> int:
    print("smoke test FAILED:", why)
    for log in sorted(home.glob("*/logs/*.log")):   # the app's own logs, for the CI output
        print(f"\n── {log.name} (last 60 lines) ──")
        print("\n".join(log.read_text(errors="replace").splitlines()[-60:]))
    return 1


if __name__ == "__main__":
    sys.exit(main())
