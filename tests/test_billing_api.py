from fastapi import FastAPI
from starlette.testclient import TestClient

from conftest import _inject
from plans import _PLANS, _period


def _client(env):
    from billing_api import router
    app = FastAPI()
    app.include_router(router)
    return TestClient(_inject(env))


def test_key_issue_persists_email_lowercased(env):
    c = _client(env)
    r = c.post("/key", json={"email": "Alice@Example.com"})
    assert r.status_code == 200
    body = r.json()
    assert body["api_key"].startswith("vsc_")
    assert body["credits_per_month"] == _PLANS["free"]
    row = env.DB.one("SELECT email, plan, period FROM keys WHERE key=?", body["api_key"])
    assert row["email"] == "alice@example.com" and row["plan"] == "free"
    assert row["period"] == _period()


def test_key_issue_without_body(env):
    c = _client(env)
    r = c.post("/key")
    assert r.status_code == 200
    assert r.json()["api_key"].startswith("vsc_")


def test_usage_reports_remaining(env):
    env.DB.exec("INSERT INTO keys(key,plan,plan_credits,bundle_used,credit_balance,status,period)"
                " VALUES('k','growth',25000,500,10,'active',?)", _period())
    c = _client(env)
    r = c.get("/usage", headers={"x-api-key": "k"})
    assert r.status_code == 200
    b = r.json()
    assert b["plan"] == "growth"
    assert b["credits_left_in_bundle"] == 24500
    assert b["payg_credits"] == 10


def test_usage_query_param_and_errors(env):
    c = _client(env)
    assert c.get("/usage").status_code == 400
    assert c.get("/usage?key=nope").status_code == 404
