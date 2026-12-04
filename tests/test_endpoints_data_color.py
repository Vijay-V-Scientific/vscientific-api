import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_color import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_color_red_hls_ordering():
    # guards the colorsys h-l-s ordering: pure red is h=0, s=100, l=50
    j = c.post("/data/color", data={"color": "#ff0000"}).json()
    assert j["hsl"] == {"h": 0.0, "s": 100.0, "l": 50.0}
    assert j["rgb"] == {"r": 255, "g": 0, "b": 0}


def test_color_short_hex_expands():
    assert c.post("/data/color", data={"color": "#0f0"}).json()["hex"] == "#00ff00"


def test_color_no_hash():
    assert c.post("/data/color", data={"color": "ff0000"}).json()["hex"] == "#ff0000"


def test_color_white_luminance():
    j = c.post("/data/color", data={"color": "#ffffff"}).json()
    assert j["luminance"] == 1.0 and j["is_dark"] is False


def test_color_red_luminance_wcag():
    # WCAG sRGB relative luminance of pure red is 0.2126
    assert c.post("/data/color", data={"color": "#ff0000"}).json()["luminance"] == 0.2126


def test_color_is_dark_black():
    assert c.post("/data/color", data={"color": "#000000"}).json()["is_dark"] is True


def test_color_invalid_400():
    assert c.post("/data/color", data={"color": "nope"}).status_code == 400
    assert c.post("/data/color", data={"color": "#12345"}).status_code == 400
