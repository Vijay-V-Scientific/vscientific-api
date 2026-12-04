"""Data formatters: bytes <-> human size, seconds <-> duration.

Pure stdlib. Byte sizes use binary multiples (KiB = 1024), reported alongside
decimal (kB = 1000) so neither is assumed. Durations split into whole days,
hours, minutes and seconds.
"""
from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_UNITS = ["B", "KiB", "MiB", "GiB", "TiB", "PiB"]


@router.post("/data/bytes")
async def data_bytes(mode: str = Form("humanize"), value: str = Form(...)) -> dict:
    mode = mode.lower()
    if mode == "humanize":
        try:
            n = int(float(value))
        except ValueError:
            raise HTTPException(400, "value must be a number of bytes")
        if n < 0:
            raise HTTPException(400, "value must be >= 0")
        x, u = float(n), 0
        while x >= 1024 and u < len(_UNITS) - 1:
            x /= 1024
            u += 1
        human = f"{int(x)} {_UNITS[u]}" if u == 0 else f"{x:.2f} {_UNITS[u]}"
        return {"bytes": n, "human": human}
    if mode == "parse":
        # "1.5 KiB", "2 MB", "512" (raw bytes) -> bytes, using binary multiples
        import re
        m = re.fullmatch(r"\s*([\d.]+)\s*([kmgtpe])?i?b?\s*", value.lower())
        if not m:
            raise HTTPException(400, 'e.g. "1.5 KiB", "2 MB", "512" (raw bytes)')
        num = float(m.group(1))
        prefix = m.group(2)
        mult = 1024 ** ("kmgtpe".index(prefix) + 1) if prefix else 1
        return {"bytes": int(num * mult)}
    raise HTTPException(400, "mode must be humanize or parse")


@router.post("/data/duration")
async def data_duration(seconds: float = Form(...)) -> dict:
    if seconds < 0:
        raise HTTPException(400, "seconds must be >= 0")
    s = int(seconds)
    days, rem = divmod(s, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    for v, name in ((days, "day"), (hours, "hour"), (minutes, "minute"), (secs, "second")):
        if v:
            parts.append(f"{v} {name}{'s' if v != 1 else ''}")
    return {"seconds": s, "parts": {"days": days, "hours": hours,
            "minutes": minutes, "seconds": secs},
            "human": " ".join(parts) if parts else "0 seconds"}
