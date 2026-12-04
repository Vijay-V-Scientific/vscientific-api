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


@router.post("/id/password")
async def id_password(length: int = Form(16), count: int = Form(1),
                      upper: bool = Form(True), digits: bool = Form(True),
                      symbols: bool = Form(True)) -> dict:
    """Generate strong passwords, each with >=1 char from every enabled class."""
    import string
    length = max(4, min(length, 128))
    count = max(1, min(count, 1000))
    classes = [string.ascii_lowercase]
    if upper:
        classes.append(string.ascii_uppercase)
    if digits:
        classes.append(string.digits)
    if symbols:
        classes.append("!@#$%^&*()-_=+[]{};:,.?")
    pool = "".join(classes)

    def gen() -> str:
        # one char from each enabled class first, then fill from the pool, then shuffle
        chars = [secrets.choice(c) for c in classes]
        chars += [secrets.choice(pool) for _ in range(length - len(chars))]
        secrets.SystemRandom().shuffle(chars)
        return "".join(chars)

    return {"passwords": [gen() for _ in range(count)],
            "length": length, "classes": len(classes)}
