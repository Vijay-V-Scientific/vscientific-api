"""Image endpoints: inspect, strip metadata, resize, thumbnail, palette.

Handlers moved verbatim from main.py so behaviour is unchanged; split out only
to keep one concern per module.
"""
import io
import base64

from PIL import Image, ExifTags
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, Response

from common import _load, _mime

router = APIRouter()


@router.post("/image/info")
async def image_info(file: UploadFile = File(...)) -> dict:
    img = _load(await file.read())
    exif = {}
    raw = img.getexif()
    if raw:
        exif_tags = {ExifTags.TAGS.get(k, k): v for k, v in raw.items()}
        exif = {k: (str(v)[:120]) for k, v in exif_tags.items() if k in {
            "Make", "Model", "DateTime", "Orientation", "Software",
            "GPSInfo", "ImageDescription", "Artist",
        }}
    return {
        "format": img.format,
        "mode": img.mode,
        "width": img.width,
        "height": img.height,
        "megapixels": round(img.width * img.height / 1e6, 3),
        "aspect_ratio": round(img.width / img.height, 4),
        "has_exif": bool(raw),
        "exif": exif,
    }


@router.post("/image/exif-strip")
async def image_exif_strip(file: UploadFile = File(...)) -> bytes:
    img = _load(await file.read())
    data = list(img.getdata())
    clean = Image.new(img.mode, img.size)
    clean.putdata(data)
    out = io.BytesIO()
    fmt = img.format or "PNG"
    clean.save(out, format=fmt)
    return Response(out.getvalue(), media_type=_mime(fmt))


@router.post("/image/resize")
async def image_resize(
    file: UploadFile = File(...),
    width: int = Form(...),
    height: int = Form(0),
    keep_aspect: bool = Form(True),
) -> bytes:
    img = _load(await file.read())
    if keep_aspect:
        if height:
            img.thumbnail((width, height), Image.LANCZOS)
        else:
            img.thumbnail((width, width), Image.LANCZOS)
    else:
        img = img.resize((width, height or width), Image.LANCZOS)
    out = io.BytesIO()
    fmt = img.format or "PNG"
    img.save(out, format=fmt)
    return Response(out.getvalue(), media_type=_mime(fmt))


@router.post("/image/thumbnail")
async def image_thumbnail(file: UploadFile = File(...), size: int = Form(256)) -> bytes:
    img = _load(await file.read())
    img.thumbnail((size, size), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=85)
    return Response(out.getvalue(), media_type="image/jpeg")


@router.post("/image/dominant-color")
async def image_dominant_color(file: UploadFile = File(...), k: int = Form(5)) -> dict:
    img = _load(await file.read()).convert("RGB")
    img.thumbnail((128, 128), Image.LANCZOS)
    k = max(1, min(k, 10))
    q = img.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    counts = q.getcolors(maxcolors=4096) or []
    counts.sort(key=lambda t: -t[0])
    total = sum(c for c, _ in counts) or 1
    pal = q.getpalette() or []
    palette = []
    for cnt, idx in counts[:k]:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        palette.append({
            "rgb": [int(r), int(g), int(b)],
            "hex": f"#{r:02x}{g:02x}{b:02x}",
            "share": round(cnt / total, 4),
        })
    return {"palette": palette}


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
