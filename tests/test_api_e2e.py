"""End-to-end tests: each endpoint really runs against a real (in-memory) D1
and the real billing middleware. Nothing is mocked that the app depends on."""
import io
import json

import pytest
from PIL import Image

from conftest import make_image, png_part


#----------
# Health + keyless endpoints (the free demo, no key needed)
#----------
def test_health_lists_endpoints(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "/image/info" in body["endpoints"]
    assert "/qr/generate" in body["endpoints"]


def test_qr_generate_keyless(client):
    r = client.post("/qr/generate", data={"text": "https://example.com"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    img = Image.open(io.BytesIO(r.content))
    assert img.width > 0 and img.height > 0


def test_qr_generate_rejects_empty(client):
    r = client.post("/qr/generate", data={"text": "   "})
    assert r.status_code == 400


def test_text_stats_keyless(client):
    r = client.post("/text/stats", data={"text": "Hello world. A second line!"})
    assert r.status_code == 200
    body = r.json()
    assert body["words"] == 5
    assert body["sentences"] == 2
    assert body["lines"] == 1


#----------
# Image endpoints (require a key)
#----------
def test_image_requires_key(client):
    r = client.post("/image/info", files={"file": png_part()})
    assert r.status_code == 401
    assert "missing API key" in r.json()["error"]


def test_image_info(client, make_key):
    key = make_key()
    r = client.post("/image/info", files={"file": png_part(size=(40, 20))},
                    headers={"x-api-key": key})
    assert r.status_code == 200
    body = r.json()
    assert body["format"] == "PNG"
    assert body["width"] == 40 and body["height"] == 20
    assert body["megapixels"] == 0.001
    assert body["aspect_ratio"] == 2.0


def test_image_info_rejects_garbage(client, make_key):
    key = make_key()
    r = client.post("/image/info", files={"file": ("x.bin", b"not an image", "application/octet-stream")},
                    headers={"x-api-key": key})
    assert r.status_code == 400


def test_image_resize(client, make_key):
    key = make_key()
    r = client.post("/image/resize", files={"file": png_part(size=(100, 50))},
                    data={"width": "20", "height": "0", "keep_aspect": "true"},
                    headers={"x-api-key": key})
    assert r.status_code == 200
    img = Image.open(io.BytesIO(r.content))
    assert img.width == 20  # height auto -> 10, keep_aspect


def test_image_thumbnail(client, make_key):
    key = make_key()
    r = client.post("/image/thumbnail", files={"file": png_part(size=(300, 200))},
                    data={"size": "64"}, headers={"x-api-key": key})
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/jpeg"
    img = Image.open(io.BytesIO(r.content))
    assert max(img.width, img.height) <= 64


def test_image_dominant_color(client, make_key):
    key = make_key()
    r = client.post("/image/dominant-color", files={"file": png_part(color=(255, 0, 0))},
                    data={"k": "3"}, headers={"x-api-key": key})
    assert r.status_code == 200
    pal = r.json()["palette"]
    assert 1 <= len(pal) <= 3
    assert all("#" in c["hex"] for c in pal)


def test_image_exif_strip(client, make_key):
    key = make_key()
    r = client.post("/image/exif-strip", files={"file": png_part(fmt="JPEG")},
                    headers={"x-api-key": key})
    assert r.status_code == 200
    assert r.content[:2] == b"\xff\xd8"  # a real JPEG


#----------
# CSV + text
#----------
def test_csv_to_json(client, make_key):
    key = make_key()
    csv_bytes = b"name,age\nalice,30\nbob,25\n"
    r = client.post("/csv/to-json", files={"file": ("d.csv", csv_bytes, "text/csv")},
                    headers={"x-api-key": key})
    assert r.status_code == 200
    body = r.json()
    assert body["rows"] == 2
    assert body["columns"] == ["name", "age"]
    assert body["data"][0]["name"] == "alice"


#----------
# Billing: charge only on success; quota, blocked, unknown key
#----------
def test_billing_charges_on_success(env, client, make_key):
    key = make_key(plan_credits=200)
    # /text/stats costs 1
    r = client.post("/text/stats", data={"text": "one two three"}, headers={"x-api-key": key})
    assert r.status_code == 200
    row = env.DB.one("SELECT bundle_used FROM keys WHERE key=?", key)
    assert row["bundle_used"] == 1
    log = env.DB.rows("SELECT endpoint,cost,source FROM calls_log WHERE key=?", key)
    assert log and log[0]["cost"] == 1 and log[0]["source"] == "bundle"


def test_billing_free_on_error(env, client, make_key):
    key = make_key(plan_credits=200)
    # resize with no file -> 4xx, must NOT be charged
    r = client.post("/image/resize", data={"width": "10"}, headers={"x-api-key": key})
    assert r.status_code >= 400
    row = env.DB.one("SELECT bundle_used FROM keys WHERE key=?", key)
    assert row["bundle_used"] == 0


def test_billing_spills_to_payg(env, client, make_key):
    key = make_key(plan_credits=0, credit_balance=100)
    r = client.post("/image/resize", files={"file": png_part(size=(50, 50))},
                    data={"width": "10", "height": "0"}, headers={"x-api-key": key})
    assert r.status_code == 200
    row = env.DB.one("SELECT credit_balance FROM keys WHERE key=?", key)
    assert row["credit_balance"] == 100 - 3  # resize costs 3


def test_billing_over_quota_429(client, make_key):
    key = make_key(plan_credits=0, credit_balance=0)
    r = client.post("/text/stats", data={"text": "hi"}, headers={"x-api-key": key})
    assert r.status_code == 429
    assert "quota exceeded" in r.json()["error"]


def test_billing_blocked_403(client, make_key):
    key = make_key(status="blocked")
    r = client.post("/text/stats", data={"text": "hi"}, headers={"x-api-key": key})
    assert r.status_code == 403


def test_billing_unknown_key_401(client):
    r = client.post("/text/stats", data={"text": "hi"}, headers={"x-api-key": "vsc_nope"})
    assert r.status_code == 401


def test_billing_authorization_bearer(client, make_key):
    key = make_key()
    r = client.post("/text/stats", data={"text": "hi"},
                    headers={"Authorization": f"Bearer {key}"})
    assert r.status_code == 200


#----------
# /key and /usage
#----------
def test_new_key(env, client):
    r = client.post("/key", json={"email": "Dev@Example.com"})
    assert r.status_code == 200
    body = r.json()
    assert body["api_key"].startswith("vsc_")
    assert body["plan"] == "free"
    assert body["credits_per_month"] == 200
    row = env.DB.one("SELECT email, plan FROM keys WHERE key=?", body["api_key"])
    assert row["email"] == "dev@example.com"


def test_usage(env, client, make_key):
    key = make_key(plan_credits=200, bundle_used=50, credit_balance=7)
    r = client.get("/usage", headers={"x-api-key": key})
    assert r.status_code == 200
    body = r.json()
    assert body["credits_left_in_bundle"] == 150
    assert body["payg_credits"] == 7


def test_usage_unknown(env, client):
    r = client.get("/usage", headers={"x-api-key": "vsc_missing"})
    assert r.status_code == 404


#----------
# Stripe webhook: verify signature, credit a plan and a top-up
#----------
import hmac as _hmac, hashlib as _hashlib, time as _time  # noqa: E402


def _sign(secret, body):
    ts = str(int(_time.time()))
    sig = _hmac.new(secret.encode(), (f"{ts}.".encode() + body), _hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def _checkout_evt(price_id, api_key):
    return json.dumps({
        "type": "checkout.session.completed",
        "data": {"object": {
            "customer": "cus_1", "customer_email": "buyer@example.com",
            "custom_fields": [{"key": "api_key", "text": {"value": api_key}}],
            "line_items": {"data": [{"price": {"id": price_id}}]},
        }},
    }).encode()


def test_webhook_signature_rejected(env, client):
    env.STRIPE_WEBHOOK_SECRET = "whsec_test"
    r = client.post("/stripe/webhook", content=b"{}",
                    headers={"stripe-signature": "t=1,v1=bad"})
    assert r.status_code == 400
    assert "bad signature" in r.json()["error"]


def test_webhook_plan_upgrade(env, client, make_key):
    env.DB.exec("INSERT INTO products(price_id,kind,plan,plan_credits,add_credits,active)"
                " VALUES('price_starter','plan','starter',25000,NULL,1)")
    key = make_key()
    body = _checkout_evt("price_starter", key)
    sig = _sign("whsec_test", body)
    r = client.post("/stripe/webhook", content=body,
                    headers={"stripe-signature": sig, "content-type": "application/json"})
    assert r.status_code == 200
    row = env.DB.one("SELECT plan, plan_credits, bundle_used FROM keys WHERE key=?", key)
    assert row["plan"] == "starter" and row["plan_credits"] == 25000 and row["bundle_used"] == 0


def test_webhook_credit_topup(env, client, make_key):
    env.DB.exec("INSERT INTO products(price_id,kind,plan,plan_credits,add_credits,active)"
                " VALUES('price_pack','credits',NULL,NULL,5000,1)")
    key = make_key(credit_balance=100)
    body = _checkout_evt("price_pack", key)
    sig = _sign("whsec_test", body)
    r = client.post("/stripe/webhook", content=body,
                    headers={"stripe-signature": sig, "content-type": "application/json"})
    assert r.status_code == 200
    row = env.DB.one("SELECT credit_balance FROM keys WHERE key=?", key)
    assert row["credit_balance"] == 5100
