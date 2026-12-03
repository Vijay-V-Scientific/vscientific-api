import io
import sys
import pathlib

import pytest
from PIL import Image
from starlette.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from main import app, _period  # noqa: E402
from fake_d1 import FakeD1, FakeEnv  # noqa: E402


def _inject(env):
    """ASGI wrapper that puts `env` in the scope, exactly as worker.py's
    asgi.fetch(app, request, self.env) does in production."""
    async def wrapped(scope, receive, send):
        if scope["type"] == "http":
            scope["env"] = env
        await app(scope, receive, send)
    return wrapped


@pytest.fixture()
def env():
    return FakeEnv(DB=FakeD1(), STRIPE_WEBHOOK_SECRET=None)


@pytest.fixture()
def client(env):
    return TestClient(_inject(env))


@pytest.fixture()
def make_key(env):
    """Insert a key row directly and return its key string."""
    def _make(plan="free", plan_credits=200, credit_balance=0,
              bundle_used=0, status="active", email=None, period=None):
        if period is None:
            period = _period()  # keys created mid-month share the current period
        key = "vsc_test_" + str(abs(hash((plan, plan_credits, credit_balance, bundle_used))))
        env.DB.exec(
            "INSERT INTO keys(key,email,plan,plan_credits,bundle_used,credit_balance,status,period)"
            " VALUES(?,?,?,?,?,?,?,?)",
            key, email, plan, plan_credits, bundle_used, credit_balance, status, period,
        )
        return key
    return _make


def make_image(fmt="PNG", size=(20, 10), color=(255, 0, 0)):
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf.getvalue()


def png_part(name="a.png", fmt="PNG", **kw):
    return (name, make_image(fmt=fmt, **kw), f"image/{fmt.lower()}")
