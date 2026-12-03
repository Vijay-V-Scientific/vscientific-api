import io

from fastapi import FastAPI
from starlette.testclient import TestClient
from PIL import Image

from conftest import _inject


def _client():
    import fake_d1
    from endpoints_qr import router
    app = FastAPI()
    app.include_router(router)
    return TestClient(_inject(fake_d1.FakeEnv(DB=fake_d1.FakeD1())))


def test_qr_returns_png():
    c = _client()
    r = c.post("/qr/generate", data={"text": "hello"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert Image.open(io.BytesIO(r.content)).size[0] > 0


def test_qr_empty_text_400():
    c = _client()
    r = c.post("/qr/generate", data={"text": "  "})
    assert r.status_code == 400


def test_qr_color_and_size_accepted():
    c = _client()
    r = c.post("/qr/generate", data={"text": "x", "size": "8", "color": "#ff0000"})
    assert r.status_code == 200
