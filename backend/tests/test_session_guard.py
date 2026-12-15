"""The desktop app's session lock (`system/session_guard.py`)."""

import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.system.session_guard import COOKIE, SessionGuard

TOKEN = "s3cret-token"


def _client() -> TestClient:
    app = FastAPI()
    for path in ("/api/chat", "/api/ingest/ping", "/api/health", "/page"):
        app.add_api_route(path, lambda: {"ok": True})
    app.add_middleware(SessionGuard, token=TOKEN)
    return TestClient(app, base_url="http://127.0.0.1:8765", follow_redirects=False)


class SessionGuardTest(unittest.TestCase):
    def test_api_needs_the_cookie(self) -> None:
        c = _client()
        self.assertEqual(c.get("/api/chat").status_code, 401)
        c.cookies.set(COOKIE, "wrong")
        self.assertEqual(c.get("/api/chat").status_code, 401)
        c.cookies.set(COOKIE, TOKEN)
        self.assertEqual(c.get("/api/chat").status_code, 200)

    def test_url_token_becomes_a_strict_cookie(self) -> None:
        c = _client()
        r = c.get("/page?t=" + TOKEN + "&x=1")
        self.assertEqual(r.status_code, 303)
        self.assertEqual(r.headers["location"], "/page?x=1")
        self.assertIn("HttpOnly", r.headers["set-cookie"])
        self.assertIn("SameSite=Strict", r.headers["set-cookie"])
        self.assertEqual(c.get("/api/chat").status_code, 200)   # the client kept the cookie
        self.assertEqual(_client().get("/page?t=nope").status_code, 401)

    def test_routes_with_their_own_lock_stay_open(self) -> None:
        c = _client()
        self.assertEqual(c.get("/api/ingest/ping").status_code, 200)
        self.assertEqual(c.get("/api/health").status_code, 200)
        self.assertEqual(c.get("/page").status_code, 200)       # the UI shell itself isn't secret

    def test_foreign_host_and_origin_are_refused(self) -> None:
        c = _client()
        c.cookies.set(COOKIE, TOKEN)
        self.assertEqual(c.get("/api/chat", headers={"host": "evil.example"}).status_code, 403)
        self.assertEqual(c.get("/api/chat", headers={"origin": "https://evil.example"}).status_code, 403)
        self.assertEqual(c.get("/api/chat", headers={"origin": "http://localhost:8765"}).status_code, 200)


if __name__ == "__main__":
    unittest.main()
