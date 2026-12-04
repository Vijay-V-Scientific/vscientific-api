"""Data encoders: JSON beautify/minify and URL percent-encoding.

Split from endpoints_data.py to keep one concern per module. Pure stdlib.
"""
import json
from urllib.parse import quote, unquote, urlencode, parse_qsl

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()


@router.post("/data/json")
async def data_json(text: str = Form(...), mode: str = Form("pretty"),
                    indent: int = Form(2)) -> dict:
    mode = mode.lower()
    if mode not in {"validate", "pretty", "minify"}:
        raise HTTPException(400, "mode must be validate/pretty/minify")
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise HTTPException(400, f"invalid JSON: {exc.msg} at line {exc.lineno} col {exc.colno}")
    if mode == "validate":
        return {"valid": True, "type": type(obj).__name__}
    if mode == "minify":
        return {"json": json.dumps(obj, separators=(",", ":"), ensure_ascii=False), "valid": True}
    n = max(0, min(indent, 8))
    return {"json": json.dumps(obj, indent=n, ensure_ascii=False), "valid": True}


@router.post("/data/url")
async def data_url(text: str = Form(...), mode: str = Form("encode")) -> dict:
    mode = mode.lower()
    if mode == "encode":
        return {"url": quote(text, safe="")}
    if mode == "decode":
        return {"text": unquote(text)}
    if mode == "params":
        # parse a query string (with or without a leading ?) into ordered pairs
        q = text.lstrip("?")
        pairs = parse_qsl(q, keep_blank_values=True)
        return {"params": [{"key": k, "value": v} for k, v in pairs]}
    if mode == "build":
        # encode an already-parsed-style "a=1&b=2" through quote (round-trip helper)
        q = text.lstrip("?")
        pairs = parse_qsl(q, keep_blank_values=True)
        return {"url": urlencode(pairs)}
    raise HTTPException(400, "mode must be encode/decode/params/build")
