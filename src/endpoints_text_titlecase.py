"""Text: smart title case.

Capitalises each word, but keeps small words (a, of, the, and…) lower-case
unless they are the first or last word — the convention for headings and
titles. Already-capitalised words such as "iPhone" or "McCartney" are left
as the caller wrote them.
"""
from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_MAX = 5000

_SMALL = {"a", "an", "and", "as", "at", "but", "by", "for", "if", "in", "nor",
          "of", "on", "or", "per", "so", "the", "to", "up", "via", "yet"}


def _smart_title(text: str) -> str:
    words = text.split()
    out = []
    for i, w in enumerate(words):
        if i > 0 and i < len(words) - 1 and w.lower() in _SMALL and w == w.lower():
            out.append(w.lower())
        elif w and w != w.lower() and any(c.isupper() for c in w[1:]):
            out.append(w)  # camelCase / iPhone / McCartney — caller's choice
        elif w:
            out.append(w[0].upper() + w[1:].lower())
        else:
            out.append(w)
    return " ".join(out)


@router.post("/text/titlecase")
async def text_titlecase(text: str = Form(...)) -> dict:
    if len(text) > _MAX:
        raise HTTPException(400, f"text too long (max {_MAX} chars)")
    return {"title": _smart_title(text), "words": len(text.split())}
