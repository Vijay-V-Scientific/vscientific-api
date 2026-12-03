"""QR/barcode endpoints: generate a PNG or an SVG from text."""
import io

import qrcode
import qrcode.constants
from fastapi import APIRouter, Form, HTTPException, Response

router = APIRouter()


def _qr(text: str, size: int, color: str, back: str, border: int):
    img = qrcode.make(text,
                      box_size=max(1, min(size, 20)),
                      border=max(0, min(border, 16)))
    return img, color, back


@router.post("/qr/generate")
async def qr_generate(text: str = Form(...), size: int = Form(4),
                      color: str = Form("#000000"), back: str = Form("#ffffff"),
                      border: int = Form(4)) -> Response:
    if not text.strip():
        raise HTTPException(400, "text is required")
    img, color, back = _qr(text, size, color, back, border)
    img = img.convert("RGB")
    # recolour
    px = img.load()
    fg = tuple(int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    bg = tuple(int(back.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    for y in range(img.height):
        for x in range(img.width):
            px[x, y] = fg if px[x, y][0] < 128 else bg
    out = io.BytesIO()
    img.save(out, format="PNG")
    return Response(out.getvalue(), media_type="image/png")


@router.post("/qr/svg")
async def qr_svg(text: str = Form(...), border: int = Form(4)) -> Response:
    if not text.strip():
        raise HTTPException(400, "text is required")
    img = qrcode.make(text, border=max(0, min(border, 16)))
    # render as a vector SVG using the module matrix
    from qrcode.image.svg import SvgPathImage
    factory = qrcode.QRCode(image_factory=SvgPathImage, border=max(0, min(border, 16)))
    factory.add_data(text)
    factory.make(fit=True)
    svg_img = factory.make_image()
    buf = io.BytesIO()
    svg_img.save(buf)
    return Response(buf.getvalue(), media_type="image/svg+xml")
