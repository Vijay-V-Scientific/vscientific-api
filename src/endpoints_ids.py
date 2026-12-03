"""Identifier utilities: UUIDs, random tokens and URL slugs. Pure stdlib."""
import re
import uuid
import base64
import secrets
import unicodedata

from fastapi import APIRouter, Form

router = APIRouter()


@router.get("/id/uuid")
async def id_uuid(n: int = 1) -> dict:
    n = max(1, min(n, 1000))
    return {"uuids": [str(uuid.uuid4()) for _ in range(n)]}


@router.get("/id/token")
async def id_token(n: int = 1, length: int = 32, urlsafe: bool = True) -> dict:
    n = max(1, min(n, 1000))
    length = max(8, min(length, 128))

    def gen() -> str:
        b = secrets.token_bytes(length)
        if urlsafe:
            return base64.urlsafe_b64encode(b).decode().rstrip("=")
        return b.hex()

    return {"tokens": [gen() for _ in range(n)]}


@router.post("/id/slug")
async def id_slug(text: str = Form(...)) -> dict:
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return {"slug": s}
