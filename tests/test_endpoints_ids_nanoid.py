import re
import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_ids_nanoid import router, _ALPHABET  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_nanoid_default():
    j = c.post("/id/nanoid").json()
    assert j["count"] == 1 and j["size"] == 21
    assert len(j["ids"][0]) == 21
    assert all(ch in _ALPHABET for ch in j["ids"][0])


def test_nanoid_size_and_count():
    j = c.post("/id/nanoid", data={"size": "10", "count": "5"}).json()
    assert len(j["ids"]) == 5 and all(len(i) == 10 for i in j["ids"])


def test_nanoid_default_alphabet_is_64():
    # the reference NanoID alphabet has 64 URL-safe characters
    assert len(_ALPHABET) == 64
    assert set(_ALPHABET) == set("-_0123456789abcdefghijklmnopqrstuvwxyz" "ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def test_nanoid_custom_alphabet():
    j = c.post("/id/nanoid", data={"size": "8", "alphabet": "ab"}).json()
    assert all(set(i) <= {"a", "b"} for i in j["ids"])


def test_nanoid_unique():
    ids = c.post("/id/nanoid", data={"count": "50", "size": "16"}).json()["ids"]
    assert len(set(ids)) == 50  # collision practically impossible at 16 chars


def test_nanoid_urlsafe_chars():
    # default alphabet is URL/query-safe (no padding, no %-encodable chars)
    j = c.post("/id/nanoid", data={"size": "40"}).json()
    assert re.fullmatch(r"[A-Za-z0-9_-]+", j["ids"][0])


def test_nanoid_bad_size_400():
    assert c.post("/id/nanoid", data={"size": "0"}).status_code == 400
    assert c.post("/id/nanoid", data={"size": "1001"}).status_code == 400


def test_nanoid_bad_count_400():
    assert c.post("/id/nanoid", data={"count": "0"}).status_code == 400


def test_nanoid_small_alphabet_400():
    assert c.post("/id/nanoid", data={"alphabet": "a"}).status_code == 400
