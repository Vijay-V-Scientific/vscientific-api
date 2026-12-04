"""Data identification & encoding: MIME guessing and text <-> hex.

Pure stdlib. MIME uses Python's mimetypes table (good for common web/file
types; not exhaustive for obscure extensions, where it returns null).
"""
import mimetypes

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()


@router.post("/data/mime")
async def data_mime(name: str = Form(...)) -> dict:
    # accept "a.png", ".png" or a bare "png"; guess_type needs "name.ext",
    # and treats a leading dot as a dotfile with no extension, so normalise.
    target = name.lstrip(".")
    if "." not in target:
        target = "file." + target
    mime_type, encoding = mimetypes.guess_type(target)
    return {"name": name, "mime": mime_type, "encoding": encoding,
            "known": mime_type is not None}


@router.post("/data/hex")
async def data_hex(text: str = Form(...), mode: str = Form("encode")) -> dict:
    mode = mode.lower()
    if mode == "encode":
        return {"hex": text.encode("utf-8").hex()}
    if mode == "decode":
        try:
            return {"text": bytes.fromhex(text.strip()).decode("utf-8")}
        except ValueError:
            raise HTTPException(400, "invalid hex (need an even number of hex digits)")
    raise HTTPException(400, "mode must be encode or decode")
