"""Text tools: regular expressions and placeholder (lorem) text.

Split from endpoints_text.py to keep one concern per module. Pure stdlib.
Regex runs are bounded by text/pattern/match caps; Python's `re` can still
backtrack on a pathological pattern, so the Worker's CPU limit is the last
line of defence (documented rather than hidden).
"""
import re
import secrets

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_MAX_TEXT = 20000
_MAX_PATTERN = 500
_MAX_MATCHES = 200

_LOREM = """lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod
tempor incididunt ut labore et dolore magna aliqua enim ad minim veniam quis
nostrud exercitation ullamco laboris nisi aliquip ex ea commodo consequat
duis aute irure in reprehenderit voluptate velit esse cillum eu fugiat nulla
pariatur excepteur sint occaecat cupidatat non proident sunt culpa qui
officia deserunt mollit anim id est laborum""".split()

_FLAGS = {"i": re.IGNORECASE, "m": re.MULTILINE, "s": re.DOTALL, "x": re.VERBOSE}


def _one(m):
    return {"text": m.group(0), "start": m.start(), "end": m.end(),
            "groups": list(m.groups())}


@router.post("/text/regex")
async def text_regex(text: str = Form(...), pattern: str = Form(...),
                     mode: str = Form("findall"), replacement: str = Form(""),
                     flags: str = Form("")) -> dict:
    mode = mode.lower()
    if mode not in {"match", "search", "findall", "replace", "split"}:
        raise HTTPException(400, "mode must be match/search/findall/replace/split")
    if len(pattern) > _MAX_PATTERN:
        raise HTTPException(400, f"pattern too long (max {_MAX_PATTERN} chars)")
    if len(text) > _MAX_TEXT:
        raise HTTPException(400, f"text too long (max {_MAX_TEXT} chars)")
    f = 0
    for ch in flags.lower().replace(" ", ""):
        if ch not in _FLAGS:
            raise HTTPException(400, "flags must be a subset of i, m, s, x")
        f |= _FLAGS[ch]
    try:
        rx = re.compile(pattern, f)
    except re.error as exc:
        raise HTTPException(400, f"invalid pattern: {exc}")

    if mode == "split":
        parts = rx.split(text, maxsplit=_MAX_MATCHES)
        return {"mode": mode, "parts": parts, "count": len(parts)}
    if mode == "replace":
        new, n = rx.subn(replacement, text, count=_MAX_MATCHES)
        return {"mode": mode, "result": new, "replacements": n}
    if mode == "findall":
        ms = list(rx.finditer(text))
        return {"mode": mode, "matched": bool(ms), "count": len(ms),
                "truncated": len(ms) > _MAX_MATCHES,
                "matches": [_one(m) for m in ms[:_MAX_MATCHES]]}
    m = rx.match(text) if mode == "match" else rx.search(text)
    return {"mode": mode, "matched": bool(m), "count": 1 if m else 0,
            "matches": [_one(m)] if m else []}


def _sentence():
    n = secrets.randbelow(10) + 6
    return " ".join(secrets.choice(_LOREM) for _ in range(n)).capitalize() + "."


def _paragraph():
    return " ".join(_sentence() for _ in range(secrets.randbelow(4) + 3))


@router.post("/text/lorem")
async def text_lorem(kind: str = Form("paragraphs"), count: int = Form(1)) -> dict:
    kind = kind.lower()
    if kind not in {"words", "sentences", "paragraphs"}:
        raise HTTPException(400, "kind must be words/sentences/paragraphs")
    count = max(1, min(count, 100))
    if kind == "words":
        body = " ".join(secrets.choice(_LOREM) for _ in range(count))
    elif kind == "sentences":
        body = " ".join(_sentence() for _ in range(count))
    else:
        body = "\n\n".join(_paragraph() for _ in range(count))
    return {"kind": kind, "count": count, "text": body}
