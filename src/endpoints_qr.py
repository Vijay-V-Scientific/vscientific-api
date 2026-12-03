"""QR code endpoints."""
import io

import qrcode
from fastapi import APIRouter, Form, HTTPException, Response

router = APIRouter()


@router.post("/qr/generate")
async def qr_generate(text: str = Form(...), size: int = Form(10), color: str = Form("#000000")) -> bytes:
    if not text.strip():
        raise HTTPException(status_code=400, detail="text is required")
    qr = qrcode.QRCode(box_size=max(1, min(size, 40)), border=2)
    qr.add_data(text)
    qr.make(fit=True)
    try:
        img = qr.make_image(fill_color=color, back_color="white")
    except Exception:  # noqa: BLE001
        img = qr.make_image()
    out = io.BytesIO()
    img.save(out, format="PNG")
    return Response(out.getvalue(), media_type="image/png")
