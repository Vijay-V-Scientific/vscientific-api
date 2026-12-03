import asyncio

from fake_d1 import FakeD1
from billing_engine import _check, _commit
from plans import _period


def _seed(db, key="k", plan_credits=100, bundle_used=0, credit_balance=0, status="active", period=None):
    db.exec("INSERT INTO keys(key,plan,plan_credits,bundle_used,credit_balance,status,period)"
            " VALUES(?,?,?,?,?,?,?)", key, "free", plan_credits, bundle_used, credit_balance, status,
            period if period is not None else _period())


def test_check_ok_from_bundle():
    db = FakeD1()
    _seed(db, plan_credits=100, bundle_used=10)
    assert asyncio.run(_check(db, "k", 5)) == ("ok", "bundle")


def test_check_nokey():
    db = FakeD1()
    assert asyncio.run(_check(db, "missing", 1)) == ("nokey", None)


def test_check_blocked():
    db = FakeD1()
    _seed(db, status="blocked")
    assert asyncio.run(_check(db, "k", 1)) == ("blocked", None)


def test_check_spills_to_credits():
    db = FakeD1()
    _seed(db, plan_credits=100, bundle_used=99, credit_balance=10)
    assert asyncio.run(_check(db, "k", 5)) == ("ok", "credits")


def test_check_over():
    db = FakeD1()
    _seed(db, plan_credits=100, bundle_used=100, credit_balance=1)
    assert asyncio.run(_check(db, "k", 5)) == ("over", None)


def test_check_resets_on_new_period():
    db = FakeD1()
    _seed(db, plan_credits=100, bundle_used=95, period="2000-01")
    assert asyncio.run(_check(db, "k", 50)) == ("ok", "bundle")  # bundle_used reset -> room
    assert db.one("SELECT bundle_used FROM keys WHERE key='k'")["bundle_used"] == 0


def test_commit_bundle_increments_and_logs():
    db = FakeD1()
    _seed(db, plan_credits=100)
    asyncio.run(_commit(db, "k", 3, "bundle"))
    assert db.one("SELECT bundle_used FROM keys WHERE key='k'")["bundle_used"] == 3
    assert db.rows("SELECT cost,source FROM calls_log WHERE key='k'") == [{"cost": 3, "source": "bundle"}]


def test_commit_credits_decrements():
    db = FakeD1()
    _seed(db, plan_credits=0, credit_balance=50)
    asyncio.run(_commit(db, "k", 4, "credits"))
    assert db.one("SELECT credit_balance FROM keys WHERE key='k'")["credit_balance"] == 46
    assert db.rows("SELECT source FROM calls_log WHERE key='k'")[0]["source"] == "credits"
