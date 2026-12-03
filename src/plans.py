"""The billing catalog: what each endpoint costs and what each plan grants."""
import datetime as _dt

_PLANS = {"free": 200, "starter": 25000, "growth": 100000, "scale": 500000}

# credits charged per endpoint
_COST = {
    "/text/stats": 1, "/csv/to-json": 1, "/image/info": 1,
    "/qr/generate": 2, "/image/dominant-color": 2, "/image/exif-strip": 2,
    "/image/resize": 3, "/image/thumbnail": 3,
}
_KEYLESS = {"/qr/generate", "/text/stats"}   # free demo endpoints, no key needed


def _period():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m")
