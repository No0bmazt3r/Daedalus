"""Does a built desktop app start? Run by the release workflow after each build.

    python desktop/smoke.py <path to the daedalus executable>

Starts it with `--headless` against an empty, throwaway data folder, then checks
what a fresh install must do: answer the liveness probe, serve the UI, lock the
API without the window's cookie, keep the rig link behind its own token, and
start with an empty knowledge graph. Exit code 0 = releasable. Stdlib only, so
it runs on the bare runner Python.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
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
    proc = subprocess.Popen([exe, "--headless"], env=env)
    try:
        for _ in range(360):                       # 3 min: first start builds every database
            if proc.poll() is not None:
                return fail(home, f"the app exited with code {proc.returncode} before answering")
            if status("/api/health") == 200:
                break
            time.sleep(0.5)
        else:
            return fail(home, "no answer on /api/health within 3 minutes")

        wrong = {p: (status(p), want) for p, want in EXPECT.items() if status(p) != want}
        if wrong:
            return fail(home, "unexpected answers: " + ", ".join(
                f"{p} gave {got}, expected {want}" for p, (got, want) in wrong.items()))
        graph = next(home.glob("*/config/knowledge_graph.yaml"), None)
        if graph is None or graph.read_text().split() != ["nodes:", "[]", "edges:", "[]"]:
            return fail(home, f"a fresh install must start with an empty graph, found {graph}")
        print("smoke test passed:", ", ".join(f"{p} {w}" for p, w in EXPECT.items()), "+ empty graph")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()


def fail(home: Path, why: str) -> int:
    print("smoke test FAILED:", why)
    for log in sorted(home.glob("*/logs/*.log")):   # the app's own logs, for the CI output
        print(f"\n── {log.name} (last 60 lines) ──")
        print("\n".join(log.read_text(errors="replace").splitlines()[-60:]))
    return 1


if __name__ == "__main__":
    sys.exit(main())
