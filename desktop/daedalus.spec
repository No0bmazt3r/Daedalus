# PyInstaller recipe for the desktop app. Run from the repo root:
#   desktop/.venv/bin/pyinstaller desktop/daedalus.spec --noconfirm --distpath desktop/build/dist --workpath desktop/build/work
# Needs `pnpm build` first (frontend/dist). Builds for the OS it runs on only.
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = Path(SPECPATH).parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))      # so collect_submodules("app") can see the package

# The backend's own non-Python files (migrations SQL, catalogues, the graph
# seed, prompts), kept at the same place under `app/` so `__file__` paths hold.
datas = [
    (str(f), str(f.parent.relative_to(BACKEND)))
    for f in (BACKEND / "app").rglob("*")
    if f.is_file() and f.suffix not in (".py", ".pyc")
]
datas.append((str(ROOT / "frontend" / "dist"), "frontend/dist"))
datas.append((str(ROOT / "desktop" / "splash.html"), "desktop"))

# Routers, stores and uvicorn's protocol modules are partly imported by name at
# runtime; chromadb picks its segment, telemetry and API implementations by
# string, so it is collected whole.
hiddenimports = collect_submodules("app") + collect_submodules("uvicorn")
binaries = []
for pkg in ("chromadb", "onnxruntime", "tokenizers"):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hiddenimports += h
hiddenimports = [m for m in hiddenimports if not m.startswith("chromadb.test")]   # excluded below

a = Analysis(
    [str(ROOT / "desktop" / "launcher.py")],
    pathex=[str(BACKEND)],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    # The window uses the system web view; never ship a second browser engine.
    # Trimmed by measurement, each kept out only while desktop/smoke.py (which opens
    # chromadb) still passes: chromadb.test is chromadb's own test suite; uvloop is
    # an optional speed-up uvicorn falls back from (16 MB, Linux only). Not grpc:
    # chromadb imports it at startup (telemetry), and the smoke test fails without it.
    excludes=["PyQt5", "PyQt6", "PySide2", "PySide6", "cefpython3", "tkinter",
              "chromadb.test", "uvloop"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="daedalus",
    console=False,
    upx=False,
    icon=str(ROOT / "desktop" / "daedalus.ico"),   # Windows exe; Linux uses the .desktop icon
)
coll = COLLECT(exe, a.binaries, a.datas, name="daedalus", upx=False)
