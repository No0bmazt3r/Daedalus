"""The desktop app's lock on its own API.

`desktop/launcher.py` makes a random token per launch and sets it as
`DAEDALUS_SESSION_TOKEN` before starting uvicorn in-process. Its window opens
`/?t=<token>` once; that request is answered with an HttpOnly, SameSite=Strict
cookie and a redirect to the same page without the token. From then on the
browser sends the cookie on every request, `EventSource` included (which can't
set headers), so the frontend needs no change.

Without the cookie every `/api/*` route is 401, except the ones with their own
lock: the rig link and MainUI's chat (rig tokens), Google's OAuth callback
(lands in the system browser; the `state` check guards it) and the liveness
probe the launcher uses to tell "Daedalus already runs on this port".

Host and Origin are checked too, so a web page in an ordinary browser can't
reach this API through DNS rebinding or a cross-site request.

No token set (`./daedalus.sh dev` / `start`) → the guard isn't installed.
"""

from __future__ import annotations

import secrets
from http.cookies import SimpleCookie
from urllib.parse import parse_qsl, urlencode

COOKIE = "daedalus_session"
LOCAL_HOSTS = {"127.0.0.1", "localhost"}
OPEN_PREFIXES = ("/api/ingest", "/api/rig-chat", "/api/google/callback", "/api/health")


def _host(value: str) -> str:
    # "127.0.0.1:8765" → "127.0.0.1"; IPv6 isn't served, so no bracket handling.
    return value.rsplit(":", 1)[0] if value.count(":") == 1 else value


class SessionGuard:
    """Pure ASGI middleware: streaming responses pass through untouched."""

    def __init__(self, app, token: str) -> None:  # noqa: ANN001
        self.app = app
        self.token = token

    async def __call__(self, scope, receive, send) -> None:  # noqa: ANN001
        if scope["type"] != "http":                # lifespan; the app has no websockets
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        path = scope["path"]

        if _host(headers.get("host", "")) not in LOCAL_HOSTS:
            return await _reply(send, 403, b"host not allowed")
        origin = headers.get("origin")
        if origin and _host(origin.split("://", 1)[-1]) not in LOCAL_HOSTS:
            return await _reply(send, 403, b"origin not allowed")

        # The window's first request: trade the one-time URL token for the cookie.
        query = dict(parse_qsl(scope.get("query_string", b"").decode()))
        if "t" in query and not path.startswith("/api/"):
            if not secrets.compare_digest(query.pop("t"), self.token):
                return await _reply(send, 401, b"bad session token")
            location = path + ("?" + urlencode(query) if query else "")
            cookie = f"{COOKIE}={self.token}; Path=/; HttpOnly; SameSite=Strict"
            return await _reply(send, 303, b"", [(b"location", location.encode()), (b"set-cookie", cookie.encode())])

        if path.startswith("/api/") and not path.startswith(OPEN_PREFIXES):
            jar = SimpleCookie(headers.get("cookie", ""))
            got = jar[COOKIE].value if COOKIE in jar else ""
            if not secrets.compare_digest(got, self.token):
                return await _reply(send, 401, b"not signed in to this Daedalus window")

        return await self.app(scope, receive, send)


async def _reply(send, status: int, body: bytes, extra=()) -> None:  # noqa: ANN001
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"text/plain"), *extra]})
    await send({"type": "http.response.body", "body": body})
