"""Daedalus FastAPI backend.

Serves the presentation layer's preference store and chat session state; the
answering endpoint and tool routers from Layer 7 mount alongside them as they
land.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# One package per module; each keeps its HTTP routes in its own `api/`.
from .blueprints.api import corpus, graph
from .chat import chat_service
from .chat.api import assistant, chat, persona, sessions
from .db import corpus_store, migrations, paths, sqlite_util
from .forge import hardware
from .forge.api import background_jobs, embeddings, forge, providers
from .system import app_logs, live_events, session_guard
from .system.api import events, google, health, ingest, logs, maintenance, prefs, rig_chat, system
from .thread.api import thread
from .tools.api import mcp, search, tools

# Aliased: `forge.api.forge` is already imported above under that name, and the two
# shadowing each other broke router registration at import time.
from .forge import forge as forge_service

# The same records that go to stdout also go to a rotating file, so Settings →
# System can read them back without a second terminal and a container name.
app_logs.install()

log = logging.getLogger("daedalus.startup")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Bring every store to a known-good state before serving a request.

    Migrating on boot means a fresh deployment and an upgraded one reach the
    same schema without anyone remembering to run a command. `migrate` is a
    no-op when nothing is pending, so the cost is two queries per store.

    A migration failure is deliberately fatal. Serving requests against a
    database whose shape the code does not agree with produces corrupt data
    that is discovered much later — refusing to start is the cheaper failure.
    """
    paths.ensure_dirs()

    for store, applied in migrations.migrate_all().items():
        for migration in applied:
            log.info("migrated %s → %s", store, migration.label)

    # Corruption is rare but silent; quick_check is cheap enough to pay for on
    # every boot rather than discover mid-evaluation.
    for store, path in migrations.STORES.items():
        problem = sqlite_util.integrity_check(path)
        if problem:
            log.error("integrity check failed for %s (%s): %s", store, path, problem)

    # A restart ends an incognito session by definition. Sweeping at boot also
    # clears whatever a crash left behind.
    swept = chat_service.purge_ephemeral()
    if swept:
        log.info("swept %d ephemeral session(s) left by a previous run", swept)

    repaired = chat_service.repair_inline_thinking()
    if repaired:
        log.info("moved inline <think> text out of %d stored answer(s)", repaired)

    orphaned = corpus_store.fail_orphaned_runs()
    if orphaned:
        log.info("marked %d ingest run(s) interrupted by a previous shutdown as failed", orphaned)

    # Hardware detection is slow (a subprocess, an HTTP timeout, and under WSL a
    # ~2.5s PowerShell interop call) and was being paid inside the request every
    # time somebody opened the Forge. It now runs here instead: one warm-up pass
    # off the request path, then a refresh only while somebody is actually
    # watching the panel. Started, not awaited — a machine that is slow to probe
    # must not be slow to boot, and the endpoint serves whatever it has.
    hardware_task = asyncio.create_task(hardware.background_refresh())

    # The Forge's model table needs one registry manifest per catalogue tag —
    # fifty round trips, ~11s, and the answers are immutable per tag. Fetched
    # once here so the first panel open is instant instead of paying for it.
    # A thread, not the event loop: these are blocking HTTP reads.
    registry_task = asyncio.create_task(asyncio.to_thread(forge_service.warm_registry))

    # Notices model changes made outside the app — `ollama rm` in a terminal —
    # and tells every open view. Polls only while a browser is listening; see
    # `system/live_events.py`.
    watch_task = asyncio.create_task(live_events.watch_ollama())

    try:
        yield
    finally:
        # Ordinary shutdown. Without this the task is garbage-collected
        # mid-sleep and asyncio complains about it on the way out.
        for task in (hardware_task, registry_task, watch_task):
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

        chat_service.purge_ephemeral()


app = FastAPI(
    title="Daedalus Backend",
    version="0.1.0",  # x-release-please-version (bumped by the release PR; do not edit by hand)
    description="Local orchestration + preference API for the Daedalus UI.",
    lifespan=lifespan,
)

# The Vite dev server proxies /api, so same-origin covers normal development.
# These origins keep a directly-pointed frontend working too.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "PUT", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

# The desktop app's per-launch lock (`desktop/launcher.py`): no route sees a
# request it refuses. Unset under dev/start.
if os.environ.get("DAEDALUS_SESSION_TOKEN"):
    app.add_middleware(session_guard.SessionGuard, token=os.environ["DAEDALUS_SESSION_TOKEN"])

# Any successful write under these prefixes tells every open view to re-read,
# so a change made in one window shows in all the others straight away.
_WRITE_TOPICS = (
    ("/api/corpus", "corpus"), ("/api/rag", "rag"),
    # The cloud toggle changes which models the picker may list.
    ("/api/prefs/cloud-models", "models"),
)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Any error no route anticipated: logged in full, answered with its reason.

    It used to leave as a bare "Internal Server Error" with nothing in the log,
    which is how a PDF upload failed with only "HTTP 500" to go on. Now the
    traceback goes to the Process Log and `error_logs` under a short id, and the
    response carries the reason and that id, so the toast the UI shows can be
    matched to the log line.
    """
    error_id = secrets.token_hex(4)
    logging.getLogger("daedalus.api").error(
        "error %s: %s %s failed: %s: %s", error_id, request.method, request.url.path,
        type(exc).__name__, exc, exc_info=exc,
    )
    from .db import audit_store  # noqa: PLC0415 — imported late, like the routers' stores

    audit_store.log_error(f"api {request.method} {request.url.path} [{error_id}]", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": f"{type(exc).__name__}: {exc}", "error_id": error_id},
    )


@app.middleware("http")
async def publish_writes(request, call_next):
    response = await call_next(request)
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and response.status_code < 400:
        for prefix, topic in _WRITE_TOPICS:
            # Preview is a POST only because it takes a body; it changes nothing.
            if request.url.path.startswith(prefix) and request.url.path != "/api/corpus/preview":
                live_events.publish(topic)
    return response


app.include_router(health.router)
app.include_router(prefs.router)
app.include_router(sessions.router)
app.include_router(logs.router)
app.include_router(thread.router)
app.include_router(providers.router)
app.include_router(system.router)
app.include_router(ingest.router)
app.include_router(rig_chat.router)
app.include_router(google.router)
app.include_router(forge.router)
app.include_router(graph.router)
app.include_router(corpus.router)
app.include_router(embeddings.router)
app.include_router(search.router)
app.include_router(tools.router)
app.include_router(mcp.router)
app.include_router(maintenance.router)
app.include_router(chat.router)
app.include_router(events.router)
app.include_router(background_jobs.router)
app.include_router(assistant.router)
app.include_router(persona.router)


# ── Serve the built dashboard ────────────────────────────────────────────────
# `./daedalus.sh start` builds the Vite bundle into frontend/dist and points
# DAEDALUS_STATIC_DIR at it, and this one process serves both the API and the
# UI — same origin, one port, no CORS. Under `dev` the directory doesn't exist
# and this block is skipped, because the Vite dev server owns the UI and
# proxies /api back here.
_static_dir = Path(os.environ.get("DAEDALUS_STATIC_DIR", "static"))

if _static_dir.is_dir():
    # Hashed build assets: safe to cache hard.
    app.mount(
        "/assets",
        StaticFiles(directory=_static_dir / "assets"),
        name="assets",
    )

    _index = _static_dir / "index.html"

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str) -> FileResponse:
        """Serve real files when they exist, else hand back index.html.

        The router is client-side, so a deep link like /device/x/chat has no
        file behind it and must still boot the app. Declared after every API
        router so it can only ever catch what they didn't.
        """
        # …except under /api, where catching what the routers didn't is the
        # wrong answer. A stale image that predates an endpoint would serve
        # index.html with a 200, and the client would fail parsing HTML as
        # JSON instead of seeing an honest 404.
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail=f"no such endpoint: /{full_path}")

        candidate = (_static_dir / full_path).resolve()
        # Guard against ../ escaping the static root.
        if (
            full_path
            and _static_dir.resolve() in candidate.parents
            and candidate.is_file()
        ):
            return FileResponse(candidate)
        return FileResponse(_index)
