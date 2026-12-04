"""IDs: NanoID generation.

A NanoID is a short, URL-safe random string (the alphabet is 64 chars). Uses
the cryptographic `secrets` module, so IDs are unguessable. The default
alphabet and 21-char size match the reference NanoID implementation.
"""
import secrets

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_ALPHABET = "_-0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


@router.post("/id/nanoid")
async def id_nanoid(size: int = Form(21), count: int = Form(1),
                    alphabet: str = Form("")) -> dict:
    if not 1 <= size <= 1000:
        raise HTTPException(400, "size must be 1..1000")
    if not 1 <= count <= 1000:
        raise HTTPException(400, "count must be 1..1000")
    alpha = alphabet or _ALPHABET
    if len(set(alpha)) < 2:
        raise HTTPException(400, "alphabet needs at least 2 distinct characters")
    ids = ["".join(secrets.choice(alpha) for _ in range(size)) for _ in range(count)]
    return {"ids": ids, "count": len(ids), "size": size, "alphabet": alpha}
