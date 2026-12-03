"""Text endpoints: statistics, case conversion, keyword extraction, sentiment.

Pure stdlib (a small built-in word list for sentiment), so it runs on the
$5/mo Worker with no model or GPU.
"""
import re
from collections import Counter

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_POSITIVE = set("""
good great awesome excellent amazing wonderful fantastic love liked like happy
pleased nice beautiful perfect best enjoy enjoyed success successful win won
recommend recommended easy fast fun brilliant superb superbly outstanding
improve improved helpful value valuable smooth clean reliable
""".split())
_NEGATIVE = set("""
bad terrible awful horrible hate hated dislike disliked poor worst fail failed
failure slow buggy broken difficult hard confusing useless ugly error errors
crash crashed disappointed disappointing waste wasting annoying annoyingly
expensive unreliable
""".split())
_STOP = set("""
a an the and or but if then else for to of in on at by with from is are was
were be been being this that these those it its as not no do does did done you
your yours we our they their he she his her me my mine
""".split())


@router.post("/text/stats")
async def text_stats(text: str = Form(...)) -> dict:
    words = text.split()
    return {
        "characters": len(text),
        "characters_no_space": len(text.replace(" ", "")),
        "words": len(words),
        "sentences": text.count(".") + text.count("!") + text.count("?"),
        "lines": text.count("\n") + 1,
        "readability_words_per_min": round(len(words) / 200, 2),
    }


@router.post("/text/keywords")
async def text_keywords(text: str = Form(...), top: int = 10) -> dict:
    top = max(1, min(top, 100))
    words = re.findall(r"[a-zA-Z][a-zA-Z'-]{2,}", text.lower())
    counts = Counter(w for w in words if w not in _STOP)
    return {"keywords": [{"word": w, "count": c} for w, c in counts.most_common(top)]}


@router.post("/text/case")
async def text_case(text: str = Form(...), mode: str = Form("upper")) -> dict:
    mode = mode.lower()
    words = text.split()
    conv = {
        "upper": lambda: text.upper(),
        "lower": lambda: text.lower(),
        "title": lambda: text.title(),
        "sentence": lambda: ". ".join(s.strip().capitalize() for s in re.split(r"[.!?]+", text) if s.strip()),
        "camel": lambda: (lambda ws: ws[0].lower() + "".join(w.capitalize() for w in ws[1:]))(
            re.split(r"[^a-zA-Z0-9]+", text)),
        "snake": lambda: re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_").lower(),
        "kebab": lambda: re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower(),
    }
    if mode not in conv:
        raise HTTPException(400, f"unknown mode; use one of {', '.join(sorted(conv))}")
    return {"result": conv[mode](), "mode": mode}


@router.post("/text/sentiment")
async def text_sentiment(text: str = Form(...)) -> dict:
    words = re.findall(r"[a-zA-Z']+", text.lower())
    pos = sum(1 for w in words if w in _POSITIVE)
    neg = sum(1 for w in words if w in _NEGATIVE)
    total = pos + neg
    score = 0.0 if total == 0 else round((pos - neg) / total, 3)
    label = "neutral" if -0.15 < score < 0.15 else ("positive" if score > 0 else "negative")
    return {"score": score, "label": label, "positive": pos, "negative": neg, "words": len(words)}
