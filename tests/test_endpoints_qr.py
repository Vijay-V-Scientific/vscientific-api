import io

from fastapi import FastAPI
from starlette.testclient import TestClient
from PIL import Image

from endpoints_qr import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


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


def test_qr_svg_returns_xml():
    r = _client().post("/qr/svg", data={"text": "hello world"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/svg+xml"
    assert "<svg" in r.text[:80]


def test_qr_svg_rejects_empty():
    assert _client().post("/qr/svg", data={"text": "   "}).status_code == 400


def test_qr_color_applied():
    # a red QR on white must contain red pixels (not the default black)
    import io
    from PIL import Image
    r = _client().post("/qr/generate", data={"text": "hi", "color": "#ff0000"})
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    has_red = any(px == (255, 0, 0) for px in img.getdata())
    has_black = any(px == (0, 0, 0) for px in img.getdata())
    assert has_red and not has_black
