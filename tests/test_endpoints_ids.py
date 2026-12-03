import re

from fastapi import FastAPI
from starlette.testclient import TestClient

from endpoints_ids import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_uuid_single_is_valid_v4():
    u = _client().get("/id/uuid").json()["uuids"][0]
    assert re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", u)


def test_uuid_n_and_cap():
    assert len(_client().get("/id/uuid", params={"n": 5}).json()["uuids"]) == 5
    assert len(_client().get("/id/uuid", params={"n": 9999}).json()["uuids"]) == 1000


def test_uuids_unique():
    u = _client().get("/id/uuid", params={"n": 50}).json()["uuids"]
    assert len(set(u)) == 50


def test_token_urlsafe_and_hex():
    c = _client()
    assert len(c.get("/id/token").json()["tokens"][0]) == 43  # 32 bytes, urlsafe b64
    hexed = c.get("/id/token", params={"urlsafe": "false", "length": 16}).json()["tokens"][0]
    assert re.fullmatch(r"[0-9a-f]{32}", hexed)


def test_slug():
    assert _client().post("/id/slug", data={"text": "Hello, World! 2026"}).json()["slug"] == "hello-world-2026"


def test_slug_strips_accents():
    assert _client().post("/id/slug", data={"text": "Café Über"}).json()["slug"] == "cafe-uber"
