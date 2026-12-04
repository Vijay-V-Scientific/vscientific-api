import io

from fastapi import FastAPI
from starlette.testclient import TestClient
from PIL import Image

from conftest import png_part
from endpoints_image_ops import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_convert():
    r = _client().post("/image/convert", files={"file": png_part()}, data={"fmt": "webp"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/webp"
    assert Image.open(io.BytesIO(r.content)).format == "WEBP"


def test_convert_bad_fmt():
    r = _client().post("/image/convert", files={"file": png_part()}, data={"fmt": "xyz"})
    assert r.status_code == 400


def test_crop():
    r = _client().post("/image/crop", files={"file": png_part(size=(100, 100))},
                       data={"left": "10", "top": "10", "width": "40", "height": "40"})
    assert r.status_code == 200
    assert Image.open(io.BytesIO(r.content)).size == (40, 40)


def test_crop_rejects_zero():
    r = _client().post("/image/crop", files={"file": png_part()},
                       data={"left": "0", "top": "0", "width": "0", "height": "0"})
    assert r.status_code == 400


def test_image_base64():
    r = _client().post("/image/base64", files={"file": png_part()})
    assert r.status_code == 200
    body = r.json()
    assert body["base64"].startswith("data:image/png;base64,")
    assert body["mime"] == "image/png"
    assert body["bytes"] > 0


def test_image_base64_rejects_non_image():
    r = _client().post("/image/base64",
                       files={"file": ("x.txt", b"hi", "text/plain")})
    assert r.status_code == 400
