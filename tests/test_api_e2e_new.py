"""End-to-end coverage for the endpoints added after the refactor: driven
through the real billing middleware, so keyless access and credit charges are
proven against the real D1, not just a bare FastAPI mount."""
from conftest import _period


def _balance(client, key):
    return client.get("/usage", headers={"x-api-key": key}).json()["credits_left_in_bundle"]


# keyless demo endpoints work with no key at all
def test_uuid_keyless(client):
    r = client.get("/id/uuid", params={"n": 3})
    assert r.status_code == 200 and len(r.json()["uuids"]) == 3


def test_token_keyless(client):
    assert client.get("/id/token").status_code == 200


# keyless endpoints still charge when a key IS sent
def test_uuid_charges_when_keyed(client, make_key):
    key = make_key(plan_credits=200)
    assert _balance(client, key) == 200
    assert client.get("/id/uuid", headers={"x-api-key": key}).status_code == 200
    assert _balance(client, key) == 199


def test_slug_requires_key(client):
    assert client.post("/id/slug", data={"text": "hi"}).status_code == 401


def test_slug_charges_one(client, make_key):
    key = make_key(plan_credits=50)
    r = client.post("/id/slug", data={"text": "Hello World"}, headers={"x-api-key": key})
    assert r.status_code == 200 and r.json()["slug"] == "hello-world"
    assert _balance(client, key) == 49


def test_hash_charges_one(client, make_key):
    key = make_key(plan_credits=50)
    r = client.post("/data/hash", data={"text": "abc"}, headers={"x-api-key": key})
    assert r.status_code == 200
    assert r.json()["hashes"]["sha256"].startswith("ba7816bf")
    assert _balance(client, key) == 49


def test_sentiment_charges_one(client, make_key):
    key = make_key(plan_credits=50)
    r = client.post("/text/sentiment", data={"text": "great good love"}, headers={"x-api-key": key})
    assert r.status_code == 200 and r.json()["label"] == "positive"
    assert _balance(client, key) == 49


def test_keywords_case_base64_charge_each(client, make_key):
    key = make_key(plan_credits=50)
    h = {"x-api-key": key}
    assert client.post("/text/keywords", data={"text": "cat cat dog"}, headers=h).status_code == 200
    assert client.post("/text/case", data={"text": "Hi There", "mode": "snake"}, headers=h).status_code == 200
    assert client.post("/data/base64", data={"text": "hi"}, headers=h).status_code == 200
    assert _balance(client, key) == 47


def test_every_advertised_endpoint_is_charged_or_keyless(client, make_key):
    # guard: the health list and the billing table must stay in sync
    from main import ENDPOINTS
    from plans import _COST, _KEYLESS
    for p in ENDPOINTS:
        assert p in _COST or p in _KEYLESS, f"{p} advertised but not in billing tables"
