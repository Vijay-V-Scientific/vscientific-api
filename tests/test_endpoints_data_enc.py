import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_enc import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_mime_png():
    j = c.post("/data/mime", data={"name": "photo.png"}).json()
    assert j["mime"] == "image/png" and j["known"] is True


def test_mime_bare_extension():
    assert c.post("/data/mime", data={"name": "jpg"}).json()["mime"] == "image/jpeg"


def test_mime_unknown():
    j = c.post("/data/mime", data={"name": "file.xyz1234"}).json()
    assert j["known"] is False and j["mime"] is None


def test_hex_encode():
    assert c.post("/data/hex", data={"text": "hi"}).json()["hex"] == "6869"


def test_hex_roundtrip():
    c2 = c
    enc = c2.post("/data/hex", data={"text": "hello"}).json()["hex"]
    assert c2.post("/data/hex", data={"text": enc, "mode": "decode"}).json()["text"] == "hello"


def test_hex_decode_odd_400():
    assert c.post("/data/hex", data={"text": "abc", "mode": "decode"}).status_code == 400


def test_hex_bad_mode_400():
    assert c.post("/data/hex", data={"text": "ab", "mode": "zz"}).status_code == 400
