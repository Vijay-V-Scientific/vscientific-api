"""Data: number rounding — decimals, significant figures, or nearest multiple.

All rounding is half-up (the kind taught in school, where 0.5 goes away from
zero), using `decimal` so there are no floating-point surprises.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()


def _num(value: str) -> Decimal:
    try:
        return Decimal(value.strip())
    except (InvalidOperation, AttributeError):
        raise HTTPException(400, "value must be a number")


@router.post("/data/round")
async def data_round(value: str = Form(...), mode: str = Form("decimals"),
                     digits: int = Form(0), multiple: str = Form("1")) -> dict:
    d = _num(value)
    if mode == "decimals":
        if not 0 <= digits <= 20:
            raise HTTPException(400, "digits must be 0..20")
        q = Decimal(1).scaleb(-digits)
        out = d.quantize(q, rounding=ROUND_HALF_UP)
    elif mode == "significant":
        if not 1 <= digits <= 20:
            raise HTTPException(400, "digits must be 1..20")
        if d == 0:
            out = Decimal(0)
        else:
            exp = d.adjusted() - (digits - 1)
            out = d.quantize(Decimal(1).scaleb(exp), rounding=ROUND_HALF_UP)
    elif mode == "multiple":
        try:
            m = Decimal(multiple.strip())
        except InvalidOperation:
            raise HTTPException(400, "multiple must be a number")
        if m <= 0:
            raise HTTPException(400, "multiple must be > 0")
        q = d / m
        out = q.to_integral_value(rounding=ROUND_HALF_UP) * m
    else:
        raise HTTPException(400, 'mode must be "decimals", "significant" or "multiple"')
    # return the exact value as a string (JSON has no decimal type; str keeps
    # trailing zeros, e.g. "1.50") plus a float approximation for convenience
    return {"value": value, "mode": mode, "result": format(out, "f"),
            "float": float(out),
            "is_integer": out == out.to_integral_value()}
