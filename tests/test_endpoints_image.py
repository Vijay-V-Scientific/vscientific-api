import io

from fastapi import FastAPI
from starlette.testclient import TestClient
from PIL import Image

from conftest import png_part
from endpoints_image import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_info_reports_dimensions():
    r = _client().post("/image/info", files={"file": png_part(size=(30, 12))})
    assert r.status_code == 200
    b = r.json()
    assert b["width"] == 30 and b["height"] == 12
    assert abs(b["aspect_ratio"] - 2.5) < 1e-4


def test_resize_keeps_aspect():
    r = _client().post("/image/resize", files={"file": png_part(size=(100, 40))},
                       data={"width": "25", "height": "0", "keep_aspect": "true"})
    assert r.status_code == 200
    img = Image.open(io.BytesIO(r.content))
    assert img.width == 25 and img.height == 10


def test_thumbnail_jpeg_capped():
    r = _client().post("/image/thumbnail", files={"file": png_part(size=(500, 300))},
                       data={"size": "50"})
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert max(Image.open(io.BytesIO(r.content)).size) <= 50


def test_dominant_color_shape():
    r = _client().post("/image/dominant-color", files={"file": png_part(color=(10, 20, 30))},
                       data={"k": "2"})
    assert r.status_code == 200
    pal = r.json()["palette"]
    assert 1 <= len(pal) <= 2
    for c0 in pal:
        assert c0["hex"].startswith("#") and len(c0["rgb"]) == 3


def test_bad_file_400():
    r = _client().post("/image/info", files={"file": ("x.txt", b"plain text", "text/plain")})
    assert r.status_code == 400

