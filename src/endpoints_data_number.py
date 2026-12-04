"""Number utilities: Roman numerals and number-to-words.

Pure stdlib. Inputs are bounded integers so cost stays flat and predictable.
"""
from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
          (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
          (5, "V"), (4, "IV"), (1, "I")]
_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven",
         "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
         "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty",
         "seventy", "eighty", "ninety"]

_MAX_N = 2_000_000_000


def _words(n: int) -> str:
    if n < 0:
        return "negative " + _words(-n)
    if n < 20:
        return _ONES[n]
    if n < 100:
        t, r = divmod(n, 10)
        return _TENS[t] + ("-" + _ONES[r] if r else "")
    if n < 1000:
        h, r = divmod(n, 100)
        return _ONES[h] + " hundred" + (" " + _words(r) if r else "")
    for scale, name in ((10**9, "billion"), (10**6, "million"), (10**3, "thousand")):
        if n >= scale:
            q, r = divmod(n, scale)
            return _words(q) + " " + name + (" " + _words(r) if r else "")
    return str(n)


def _to_roman(n: int) -> str:
    out = ""
    for val, sym in _ROMAN:
        while n >= val:
            out += sym
            n -= val
    return out


@router.post("/data/roman")
async def data_roman(n: int = Form(...)) -> dict:
    if not (1 <= n <= 3999):
        raise HTTPException(400, "n must be between 1 and 3999")
    return {"number": n, "roman": _to_roman(n)}


@router.post("/data/number-words")
async def data_number_words(n: int = Form(...)) -> dict:
    if not (-_MAX_N <= n <= _MAX_N):
        raise HTTPException(400, f"out of range (max ±{_MAX_N:,})")
    return {"number": n, "words": _words(n)}
