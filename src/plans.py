"""The billing catalog: what each endpoint costs and what each plan grants."""
import datetime as _dt

_PLANS = {"free": 200, "starter": 25000, "growth": 100000, "scale": 500000}

# credits charged per endpoint
_COST = {
    "/text/stats": 1, "/csv/to-json": 1, "/image/info": 1, "/image/base64": 1,
    "/data/hash": 1, "/data/base64": 1, "/data/base32": 1, "/data/json": 1,
    "/data/url": 1, "/data/color": 1, "/data/roman": 1, "/data/number-words": 1,
    "/data/mime": 1, "/data/hex": 1, "/data/bytes": 1, "/data/duration": 1, "/data/csv": 1,
    "/data/timestamp": 1, "/data/bool": 1, "/data/round": 1,
    "/text/keywords": 1, "/text/case": 1, "/text/sentiment": 1,
    "/text/regex": 1, "/text/lorem": 1, "/text/diff": 1, "/text/transliterate": 1, "/text/phonetic": 1,
    "/text/titlecase": 1,
    "/id/uuid": 1, "/id/token": 1, "/id/slug": 1, "/id/password": 1, "/id/nanoid": 1,
    "/qr/generate": 2, "/qr/svg": 2, "/image/dominant-color": 2, "/image/exif-strip": 2,
    "/image/convert": 2, "/image/crop": 2, "/image/compress": 2,
    "/image/resize": 3, "/image/thumbnail": 3,
}
_KEYLESS = {"/qr/generate", "/text/stats", "/id/uuid", "/id/token"}  # free demo, no key


def _period():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m")
