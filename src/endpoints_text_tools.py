"""Text tools: line diff and ASCII transliteration (accent folding).

Split into its own module to keep one concern per file. Pure stdlib.
Transliteration is best-effort: NFKD decomposition plus dropping combining
marks turns 'café' into 'cafe' and ligatures like 'ﬁ' into 'fi'; characters
with no ASCII equivalent (e.g. Cyrillic) are dropped, so treat the output as
an approximation, not a guaranteed one-to-one map.
"""
import difflib
import unicodedata

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_MAX = 20000


@router.post("/text/diff")
async def text_diff(left: str = Form(...), right: str = Form(...),
                    mode: str = Form("unified")) -> dict:
    mode = mode.lower()
    if mode not in {"unified", "context"}:
        raise HTTPException(400, "mode must be unified or context")
    if len(left) > _MAX or len(right) > _MAX:
        raise HTTPException(400, f"each side too long (max {_MAX} chars)")
    a = left.splitlines(keepends=True)
    b = right.splitlines(keepends=True)
    fn = difflib.unified_diff if mode == "unified" else difflib.context_diff
    lines = list(fn(a, b, "left", "right", lineterm=""))
    added = sum(1 for l in lines if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in lines if l.startswith("-") and not l.startswith("---"))
    return {"changed": bool(lines), "added": added, "removed": removed,
            "mode": mode, "diff": "\n".join(lines)}


@router.post("/text/transliterate")
async def text_transliterate(text: str = Form(...)) -> dict:
    if len(text) > _MAX:
        raise HTTPException(400, f"text too long (max {_MAX} chars)")
    nfkd = unicodedata.normalize("NFKD", text)
    folded = "".join(c for c in nfkd if not unicodedata.combining(c))
    out = folded.encode("ascii", "ignore").decode("ascii")
    return {"text": out, "changed": out != text, "dropped": len(folded) - len(out)}
