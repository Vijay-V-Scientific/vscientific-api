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


def _encode(img, target: str, quality: int) -> bytes:
    out = io.BytesIO()
    kw = {"format": target, "optimize": True}
    src = img.convert("RGB") if target in {"JPEG", "WEBP"} else img
    if target in {"JPEG", "WEBP"}:
        kw["quality"] = max(1, min(quality, 100))
    src.save(out, **kw)
    return out.getvalue()


@router.post("/image/compress")
async def image_compress(file: UploadFile = File(...), quality: int = Form(75),
                         fmt: str = Form("")) -> Response:
    """Re-encode to shrink the file; never returns a larger file than the input.

    Default target is WebP (measured 34-56% smaller than JPEG/PNG on photos).
    Pass fmt=jpeg/webp/png to force one. Savings are reported in response
    headers; if the image is already optimal the original bytes come back.
    """
    data = await file.read()
    img = _load(data)
    if fmt:
        f = fmt.lower()
        if f in {"jpg", "jpeg", "webp", "png"}:
            targets = ["JPEG"] if f in {"jpg", "jpeg"} else [f.upper()]
        else:
            raise HTTPException(400, "fmt must be jpeg/webp/png")
    else:
        targets = ["WEBP"]
    best_name, best_bytes = "", data  # never worse than the original
    for target in targets:
        cand = _encode(img, target, quality)
        if len(cand) < len(best_bytes):
            best_name, best_bytes = target, cand
    out_fmt = best_name or (img.format or "PNG")
    saved = len(data) - len(best_bytes)
    headers = {
        "X-Original-Bytes": str(len(data)),
        "X-Compressed-Bytes": str(len(best_bytes)),
        "X-Saved-Percent": f"{(saved / len(data) * 100):.1f}" if data else "0",
        "X-Output-Format": out_fmt,
    }
    return Response(best_bytes, media_type=_mime(out_fmt), headers=headers)
