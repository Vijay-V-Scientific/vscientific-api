from starlette.testclient import TestClient

from conftest import _inject
from main import app, ENDPOINTS


def _client(env):
    return TestClient(_inject(env))


def test_health_advertises_every_public_endpoint(env):
    c = _client(env)
    body = c.get("/").json()
    assert body["status"] == "ok"
    # every advertised endpoint is actually reachable (non-404)
    assert "/image/info" in ENDPOINTS
    for p in ENDPOINTS:
        r = c.post(p)   # no body -> 4xx from validation, but NOT 404 (route exists)
        assert r.status_code != 404, f"{p} advertised but not routed"


def test_cors_headers_present(env):
    c = _client(env)
    r = c.get("/", headers={"origin": "https://example.com"})
    assert r.headers.get("access-control-allow-origin") == "*"
