import io

import pytest
from fastapi import HTTPException
from PIL import Image

from common import _load, _mime


def test_load_returns_image():
    buf = io.BytesIO()
    Image.new("RGB", (4, 3), (1, 2, 3)).save(buf, format="PNG")
    img = _load(buf.getvalue())
    assert img.size == (4, 3)


def test_load_rejects_garbage():
    with pytest.raises(HTTPException) as e:
        _load(b"definitely not an image")
    assert e.value.status_code == 400


def test_mime_lowercases_and_defaults():
    assert _mime("JPEG") == "image/jpeg"
    assert _mime(None) == "image/png"
