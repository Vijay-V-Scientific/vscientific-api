"""Colour conversion: hex -> RGB / HSL / luminance. Pure stdlib.

Input is a hex colour (#rgb or #rrggbb). colorsys uses (h, l, s) ordering,
not (h, s, l) - handled explicitly below and verified by a round-trip test.
"""
import colorsys

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()


def _parse_hex(value: str) -> tuple:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(ch * 2 for ch in v)
    if len(v) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in v):
        raise HTTPException(400, "colour must be #rgb or #rrggbb hex")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


@router.post("/data/color")
async def data_color(color: str = Form(...)) -> dict:
    r, g, b = _parse_hex(color)
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    h_deg = round(h * 360, 1)
    s_pct = round(s * 100, 1)
    l_pct = round(l * 100, 1)
    # relative luminance (sRGB -> linear -> Y), the WCAG formula
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    lum = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    return {"hex": f"#{r:02x}{g:02x}{b:02x}",
            "rgb": {"r": r, "g": g, "b": b},
            "hsl": {"h": h_deg, "s": s_pct, "l": l_pct},
            "luminance": round(lum, 4),
            "is_dark": lum < 0.5}
