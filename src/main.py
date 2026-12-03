"""V-Scientific API - image, QR/barcode, text and data endpoints.

Run locally:
    uvicorn main:app --reload --port 8000

Deploy behind Cloudflare Workers / Vercel / Railway / any WSGI+ASGI host.
No database, no secrets: stateless. Each request is billed as one unit on
the paid tiers.
"""
from __future__ import annotations

import io
import json
import csv
import datetime as _dt
import hmac
import hashlib
import time
import secrets

import qrcode
from PIL import Image, ImageOps, ExifTags
from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Request, Response
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="V-Scientific API",
    version="1.0.0",
    description=(
        "Stateless image, QR/barcode, text and data endpoints for developers. "
        "Free tier: 200 calls/month. Paid from 9 GBP/month for 25,000 calls."
    ),
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _load(img_bytes: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(img_bytes))
        img.load()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"not a valid image: {exc}") from exc
    return img


@app.get("/")
async def health() -> dict:
    return {
        "name": "V-Scientific API",
        "version": "1.0.0",
        "status": "ok",
        "endpoints": [
            "/image/info", "/image/exif-strip", "/image/resize",
            "/image/thumbnail", "/image/dominant-color",
            "/qr/generate", "/csv/to-json", "/text/stats",
        ],
    }


@app.post("/image/info")
async def image_info(file: UploadFile = File(...)) -> dict:
    img = _load(await file.read())
    exif = {}
    raw = img.getexif()
    if raw:
        exif_tags = {ExifTags.TAGS.get(k, k): v for k, v in raw.items()}
        exif = {k: (str(v)[:120]) for k, v in exif_tags.items() if k in {
            "Make", "Model", "DateTime", "Orientation", "Software",
            "GPSInfo", "ImageDescription", "Artist",
        }}
    return {
        "format": img.format,
        "mode": img.mode,
        "width": img.width,
        "height": img.height,
        "megapixels": round(img.width * img.height / 1e6, 3),
        "aspect_ratio": round(img.width / img.height, 4),
        "has_exif": bool(raw),
        "exif": exif,
    }


@app.post("/image/exif-strip")
async def image_exif_strip(file: UploadFile = File(...)) -> bytes:
    img = _load(await file.read())
    data = list(img.getdata())
    clean = Image.new(img.mode, img.size)
    clean.putdata(data)
    out = io.BytesIO()
    fmt = img.format or "PNG"
    clean.save(out, format=fmt)
    return Response(out.getvalue(), media_type=f"image/{fmt.lower()}")


@app.post("/image/resize")
async def image_resize(
    file: UploadFile = File(...),
    width: int = Form(...),
    height: int = Form(0),
    keep_aspect: bool = Form(True),
) -> bytes:
    img = _load(await file.read())
    if keep_aspect:
        target = (width, height) if height else (width, None)
        if height:
            img.thumbnail((width, height), Image.LANCZOS)
        else:
            img.thumbnail((width, width), Image.LANCZOS)
    else:
        img = img.resize((width, height or width), Image.LANCZOS)
    out = io.BytesIO()
    fmt = img.format or "PNG"
    img.save(out, format=fmt)
    return Response(out.getvalue(), media_type=f"image/{fmt.lower()}")


@app.post("/image/thumbnail")
async def image_thumbnail(file: UploadFile = File(...), size: int = Form(256)) -> bytes:
    img = _load(await file.read())
    img.thumbnail((size, size), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=85)
    return Response(out.getvalue(), media_type="image/jpeg")


@app.post("/image/dominant-color")
async def image_dominant_color(file: UploadFile = File(...), k: int = Form(5)) -> dict:
    img = _load(await file.read()).convert("RGB")
    img.thumbnail((128, 128), Image.LANCZOS)
    k = max(1, min(k, 10))
    q = img.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    counts = q.getcolors(maxcolors=4096) or []
    counts.sort(key=lambda t: -t[0])
    total = sum(c for c, _ in counts) or 1
    pal = q.getpalette() or []
    palette = []
    for cnt, idx in counts[:k]:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        palette.append({
            "rgb": [int(r), int(g), int(b)],
            "hex": f"#{r:02x}{g:02x}{b:02x}",
            "share": round(cnt / total, 4),
        })
    return {"palette": palette}


@app.post("/qr/generate")
async def qr_generate(text: str = Form(...), size: int = Form(10), color: str = Form("#000000")) -> bytes:
    if not text.strip():
        raise HTTPException(status_code=400, detail="text is required")
    qr = qrcode.QRCode(box_size=max(1, min(size, 40)), border=2)
    qr.add_data(text)
    qr.make(fit=True)
    try:
        img = qr.make_image(fill_color=color, back_color="white")
    except Exception:  # noqa: BLE001
        img = qr.make_image()
    out = io.BytesIO()
    img.save(out, format="PNG")
    return Response(out.getvalue(), media_type="image/png")


@app.post("/csv/to-json")
async def csv_to_json(file: UploadFile = File(...)) -> dict:
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample)
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(text.splitlines(), dialect=dialect)
    rows = [row for row in reader]
    return {"rows": len(rows), "columns": reader.fieldnames or [], "data": rows[:1000]}


@app.post("/text/stats")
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


# --------------------------- billing---
from starlette.responses import JSONResponse

_PLANS = {"free": 200, "starter": 25000, "growth": 100000, "scale": 500000}
# credits charged per endpoint
_COST = {
    "/text/stats": 1, "/csv/to-json": 1, "/image/info": 1,
    "/qr/generate": 2, "/image/dominant-color": 2, "/image/exif-strip": 2,
    "/image/resize": 3, "/image/thumbnail": 3,
}
_KEYLESS = {"/qr/generate", "/text/stats"}   # free demo endpoints, no key needed


def _period():
    return _dt.datetime.utcnow().strftime("%Y-%m")


async def _check(db, key, cost):
    """Decide capacity WITHOUT charging. Returns ('ok', bucket) or (reason, None).

    bucket is 'bundle' (monthly allowance) or 'credits' (permanent pay-as-you-go).
    The actual increment happens in _commit, only after the endpoint returns 2xx,
    so a malformed request that errors does not burn a credit.
    """
    row = await db.prepare("SELECT * FROM keys WHERE key=?").bind(key).first()
    if row is None:
        return "nokey", None
    if row.get("status") != "active":
        return "blocked", None
    p = _period()
    if row.get("period") != p:
        await db.prepare("UPDATE keys SET period=?, bundle_used=0 WHERE key=?").bind(p, key).run()
        row["bundle_used"] = 0
    if (row["plan_credits"] - row["bundle_used"]) >= cost:
        return "ok", "bundle"
    if (row.get("credit_balance") or 0) >= cost:
        return "ok", "credits"
    return "over", None


async def _commit(db, key, cost, bucket):
    src = "bundle" if bucket == "bundle" else "credits"
    if bucket == "bundle":
        await db.prepare(
            "UPDATE keys SET bundle_used=bundle_used+?, last_used_at=datetime('now') WHERE key=?"
        ).bind(cost, key).run()
    else:
        await db.prepare(
            "UPDATE keys SET credit_balance=credit_balance-?, last_used_at=datetime('now') WHERE key=?"
        ).bind(cost, key).run()
    await db.prepare("INSERT INTO calls_log(key,endpoint,cost,source) VALUES(?,?,?,?)").bind(key, "", cost, src).run()


async def _json(send, status, obj):
    payload = json.dumps(obj).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [[b"content-type", b"application/json"],
                            [b"content-length", str(len(payload)).encode()]]})
    await send({"type": "http.response.body", "body": payload})


class Billing:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        path = (scope.get("path") or "").rstrip("/") or "/"
        cost = _COST.get(path)
        if cost is None:
            return await self.app(scope, receive, send)
        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        key = headers.get("x-api-key") or headers.get("authorization", "").replace("Bearer ", "").strip()
        if not key:
            if path in _KEYLESS:
                return await self.app(scope, receive, send)
            return await _json(send, 401, {"error": "missing API key", "signup": "POST /key"})
        try:
            res, bucket = await _check(scope["env"].DB, key, cost)
        except Exception as e:  # noqa: BLE001
            return await _json(send, 500, {"error": f"billing check failed: {e}"})
        if res != "ok":
            code, body = {"nokey": (401, {"error": "unknown API key"}),
                          "blocked": (403, {"error": "account blocked"}),
                          "over": (429, {"error": "quota exceeded - top up credits"})}[res]
            return await _json(send, code, body)
        # Charge only if the endpoint actually succeeds (2xx): a malformed request
        # that returns 4xx is free.
        db = scope["env"].DB
        state = {"status": None, "done": False}
        async def send2(message):
            if message["type"] == "http.response.start":
                state["status"] = message["status"]
            elif message["type"] == "http.response.body":
                if not message.get("more_body", False) and not state["done"]:
                    state["done"] = True
                    if state["status"] is not None and state["status"] < 300:
                        try:
                            await _commit(db, key, cost, bucket)
                        except Exception:  # noqa: BLE001
                            pass
            await send(message)
        return await self.app(scope, receive, send2)


app.add_middleware(Billing)


@app.post("/key")
async def new_key(request: Request):
    try:
        data = await request.json()
    except Exception:  # noqa: BLE001
        data = {}
    email = (data.get("email") or "").strip().lower() or None
    key = "vsc_" + secrets.token_urlsafe(32)
    db = request.scope["env"].DB
    await db.prepare("INSERT INTO keys(key,email,plan,plan_credits,period) VALUES(?,?,?,?,?)").bind(
        key, email, "free", _PLANS["free"], _period()).run()
    return JSONResponse({"api_key": key, "plan": "free", "credits_per_month": _PLANS["free"],
                         "note": "store this key; send it as header x-api-key"})


@app.get("/usage")
async def usage(request: Request):
    key = request.headers.get("x-api-key") or request.query_params.get("key")
    if not key:
        return JSONResponse({"error": "send x-api-key header or ?key="}, status_code=400)
    db = request.scope["env"].DB
    row = await db.prepare("SELECT * FROM keys WHERE key=?").bind(key).first()
    if row is None:
        return JSONResponse({"error": "unknown key"}, status_code=404)
    p = _period()
    bu = row["bundle_used"] if row.get("period") == p else 0
    return JSONResponse({"plan": row["plan"], "credits_left_in_bundle": row["plan_credits"] - bu,
                         "payg_credits": row["credit_balance"], "period": p})


def _verify_sig(secret, sig_header, body):
    try:
        parts = dict(kv.split("=", 1) for kv in sig_header.split(","))
        ts = parts["t"]
        s1 = parts["v1"]
        if abs(int(time.time()) - int(ts)) > 300:
            return False
        msg = (f"{ts}.".encode()) + body
        expect = hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expect, s1)
    except Exception:  # noqa: BLE001
        return False


@app.post("/stripe/webhook")
async def stripe_webhook(request: Request):
    body = await request.body()
    secret = getattr(request.scope["env"], "STRIPE_WEBHOOK_SECRET", None)
    sig = request.headers.get("stripe-signature", "")
    if secret and not _verify_sig(secret, sig, body):
        return JSONResponse({"error": "bad signature"}, status_code=400)
    try:
        evt = json.loads(body)
    except Exception:  # noqa: BLE001
        return JSONResponse({"received": False, "error": "bad json"}, status_code=400)
    if evt.get("type") == "checkout.session.completed":
        obj = evt.get("data", {}).get("object", {})
        db = request.scope["env"].DB
        email = (obj.get("customer_email") or "").lower() or None
        api_key = None
        for cf in obj.get("custom_fields", []) or []:
            if cf.get("key") == "api_key":
                api_key = ((cf.get("text") or {}).get("value") or "").strip() or None
        items = (obj.get("line_items") or {}).get("data") or []
        price_id = items[0].get("price", {}).get("id") if items else None
        prod = None
        if price_id:
            prod = await db.prepare("SELECT * FROM products WHERE price_id=?").bind(price_id).first()
        if api_key:
            k = api_key
            tgt = await db.prepare("SELECT key FROM keys WHERE key=?").bind(api_key).first()
        elif email:
            tgt = await db.prepare("SELECT key FROM keys WHERE email=? ORDER BY created_at LIMIT 1").bind(email).first()
            k = tgt["key"] if tgt else None
        else:
            tgt = None
            k = None
        if k is None:
            k = "vsc_" + secrets.token_urlsafe(32)
            await db.prepare("INSERT INTO keys(key,email,plan,plan_credits,period) VALUES(?,?,?,0,?)").bind(
                k, email, "free", _period()).run()
        if not prod:
            return JSONResponse({"received": True, "credited": k, "warning": f"no product for price {price_id}"})
        if prod["kind"] == "plan":
            await db.prepare("UPDATE keys SET plan=?, plan_credits=?, period=?, bundle_used=0, stripe_customer=? WHERE key=?").bind(
                prod["plan"], prod["plan_credits"], _period(), obj.get("customer"), k).run()
        elif prod["kind"] == "credits":
            await db.prepare("UPDATE keys SET credit_balance = credit_balance + ?, stripe_customer=? WHERE key=?").bind(
                prod["add_credits"], obj.get("customer"), k).run()
    return JSONResponse({"received": True})
