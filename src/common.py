"""Shared helpers used by more than one endpoint family."""
import io

from PIL import Image
from fastapi import HTTPException


def _load(img_bytes: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(img_bytes))
        img.load()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"not a valid image: {exc}") from exc
    return img


def _mime(fmt: str) -> str:
    return f"image/{fmt.lower()}" if fmt else "image/png"
