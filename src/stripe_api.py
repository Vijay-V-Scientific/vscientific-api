"""Stripe fulfilment: verify the webhook signature and grant a plan or top-up.

Plans and credit packs are looked up in the `products` table by Stripe price id,
so a new product is added by editing data, not by redeploying.
"""
import json
import hmac
import hashlib
import time
import secrets

from fastapi import APIRouter, Request
from starlette.responses import JSONResponse

from plans import _period

router = APIRouter()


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


def _line_item_price_id(obj):
    items = (obj.get("line_items") or {}).get("data") or []
    return items[0].get("price", {}).get("id") if items else None


@router.post("/stripe/webhook")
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
    if evt.get("type") != "checkout.session.completed":
        return JSONResponse({"received": True})

    obj = evt.get("data", {}).get("object", {})
    db = request.scope["env"].DB
    email = (obj.get("customer_email") or "").lower() or None
    api_key = None
    for cf in obj.get("custom_fields", []) or []:
        if cf.get("key") == "api_key":
            api_key = ((cf.get("text") or {}).get("value") or "").strip() or None
    price_id = _line_item_price_id(obj)
    prod = None
    if price_id:
        prod = await db.prepare("SELECT * FROM products WHERE price_id=?").bind(price_id).first()

    k = api_key
    tgt = None
    if not k and email:
        tgt = await db.prepare("SELECT key FROM keys WHERE email=? ORDER BY created_at LIMIT 1").bind(email).first()
        k = tgt["key"] if tgt else None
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
