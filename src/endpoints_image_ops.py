"""Image format & encoding endpoints: convert, crop, base64 data URI.

Split out of endpoints_image.py so each module keeps one concern; handlers
moved verbatim, behaviour unchanged.
"""
import io
import base64

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, Response

from common import _load, _mime

router = APIRouter()


@router.post("/image/convert")
async def image_convert(file: UploadFile = File(...), fmt: str = Form("webp"),
                        quality: int = Form(85)) -> Response:
    img = _load(await file.read())
    fmt = fmt.lower()
    if fmt not in {"png", "jpeg", "jpg", "webp", "gif", "bmp"}:
        raise HTTPException(400, "fmt must be png/jpeg/webp/gif/bmp")
    fmt = "JPEG" if fmt in {"jpg", "jpeg"} else fmt.upper()
    out = io.BytesIO()
    if fmt == "JPEG":
        img = img.convert("RGB")
    save_kw = {"format": fmt}
    if fmt in {"JPEG", "WEBP"}:
        save_kw["quality"] = max(1, min(quality, 100))
    img.save(out, **save_kw)
    return Response(out.getvalue(), media_type=_mime(fmt))


@router.post("/image/crop")
async def image_crop(file: UploadFile = File(...), left: int = Form(0), top: int = Form(0),
                     width: int = Form(...), height: int = Form(...)) -> Response:
    img = _load(await file.read())
    if width <= 0 or height <= 0:
        raise HTTPException(400, "width and height must be positive")
    box = (left, top, left + width, top + height)
    out = io.BytesIO()
    fmt = img.format or "PNG"
    img.crop(box).save(out, format=fmt)
    return Response(out.getvalue(), media_type=_mime(fmt))


@router.post("/image/base64")
async def image_base64(file: UploadFile = File(...)) -> dict:
    data = await file.read()
    img = _load(data)  # reject non-images up front
    enc = base64.b64encode(data).decode("ascii")
    mime = _mime(img.format or "PNG")
    return {"base64": f"data:{mime};base64,{enc}", "bytes": len(data), "mime": mime}
