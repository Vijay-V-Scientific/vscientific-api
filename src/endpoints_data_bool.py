"""Data: parse boolean-ish strings.

Turns the many ways people write a boolean ("yes", "on", "1", "True", "N"…)
into a real true/false. Pure stdlib; case-insensitive.
"""
from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_TRUE = {"true", "t", "yes", "y", "on", "1", "enabled"}
_FALSE = {"false", "f", "no", "n", "off", "0", "disabled"}


@router.post("/data/bool")
async def data_bool(value: str = Form(...)) -> dict:
    v = value.strip().lower()
    if v in _TRUE:
        result, kind = True, "true"
    elif v in _FALSE:
        result, kind = False, "false"
    else:
        raise HTTPException(400, 'could not read a boolean (try yes/no, true/false, on/off, 1/0)')
    return {"input": value, "value": result, "kind": kind}
