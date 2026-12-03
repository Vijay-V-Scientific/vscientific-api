"""Text endpoints: word/character statistics (and, later, sentiment, keywords)."""
from fastapi import APIRouter, Form

router = APIRouter()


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
