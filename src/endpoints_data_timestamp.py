"""Data: timestamps — unix epoch ↔ ISO-8601 (UTC).

Pure stdlib (datetime). Always UTC. Accepts unix seconds or ISO-8601 text and
returns both forms. `auto` mode figures out which one you passed.
"""
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()


def _from_unix(value: float) -> dict:
    dt = datetime.fromtimestamp(value, tz=timezone.utc)
    return {"unix": int(value), "iso": dt.isoformat().replace("+00:00", "Z"),
            "utc": dt.strftime("%Y-%m-%d %H:%M:%S UTC")}


def _from_iso(value: str) -> dict:
    v = value.strip()
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(v)
    except ValueError:
        raise HTTPException(400, 'unrecognised timestamp (use unix seconds or ISO-8601, e.g. "2024-01-31T12:00:00Z")')
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return {"unix": int(dt.timestamp()),
            "iso": dt.isoformat().replace("+00:00", "Z"),
            "utc": dt.strftime("%Y-%m-%d %H:%M:%S UTC")}


@router.post("/data/timestamp")
async def data_timestamp(value: str = Form(...), mode: str = Form("auto")) -> dict:
    value = value.strip()
    looks_unix = bool(re.fullmatch(r"-?\d+", value))
    if mode not in ("auto", "unix", "iso"):
        raise HTTPException(400, 'mode must be "auto", "unix" or "iso"')
    if mode == "auto":
        return _from_unix(float(value)) if looks_unix else _from_iso(value)
    if mode == "unix":
        if not looks_unix:
            raise HTTPException(400, "value must be an integer number of seconds")
        return _from_unix(float(value))
    return _from_iso(value)
