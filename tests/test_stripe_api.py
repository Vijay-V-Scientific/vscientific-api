import json
import hmac
import hashlib
import time

from fastapi import FastAPI
from starlette.testclient import TestClient

from conftest import _inject


def _client(env):
    from stripe_api import router, _verify_sig
    app = FastAPI()
    app.include_router(router)
    return TestClient(_inject(env))


def _sig(secret, body):
    ts = str(int(time.time()))
    return f"t={ts},v1=" + hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()


def _evt(price_id, api_key=None, email=None):
    obj = {"customer": "cus_1", "customer_email": email,
           "line_items": {"data": [{"price": {"id": price_id}}]}}
    if api_key:
        obj["custom_fields"] = [{"key": "api_key", "text": {"value": api_key}}]
    return json.dumps({"type": "checkout.session.completed", "data": {"object": obj}}).encode()


def test_verify_sig_roundtrip():
    from stripe_api import _verify_sig
    body = b"hello"
    assert _verify_sig("s", _sig("s", body), body) is True
    assert _verify_sig("s", "t=1,v1=deadbeef", body) is False
    assert _verify_sig("s", "garbage", body) is False


def test_ignored_event_types_ok(env):
    env.STRIPE_WEBHOOK_SECRET = None
    c = _client(env)
    r = c.post("/stripe/webhook", content=json.dumps({"type": "invoice.paid"}).encode(),
               headers={"content-type": "application/json"})
    assert r.status_code == 200 and r.json() == {"received": True}


def test_credit_by_email_creates_key(env):
    env.DB.exec("INSERT INTO products(price_id,kind,add_credits,active) VALUES('p1','credits',999,1)")
    c = _client(env)
    r = c.post("/stripe/webhook", content=_evt("p1", email="Buyer@X.com"),
               headers={"content-type": "application/json"})
    assert r.status_code == 200
    row = env.DB.one("SELECT credit_balance, email FROM keys WHERE email='buyer@x.com'")
    assert row["credit_balance"] == 999


def test_unknown_price_warns_but_credits(env):
    c = _client(env)
    r = c.post("/stripe/webhook", content=_evt("price_unknown", email="solo@x.com"),
               headers={"content-type": "application/json"})
    assert r.status_code == 200
    assert "warning" in r.json() and r.json()["credited"].startswith("vsc_")
