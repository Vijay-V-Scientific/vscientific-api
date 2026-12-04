import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_timestamp import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_unix_to_iso_auto():
    j = c.post("/data/timestamp", data={"value": "0"}).json()
    assert j["iso"] == "1970-01-01T00:00:00Z" and j["unix"] == 0


def test_known_epoch():
    # 2001-09-09T01:46:40Z == 1000000000
    j = c.post("/data/timestamp", data={"value": "1000000000"}).json()
    assert j["iso"] == "2001-09-09T01:46:40Z"
    assert j["utc"] == "2001-09-09 01:46:40 UTC"


def test_iso_to_unix_auto():
    j = c.post("/data/timestamp", data={"value": "2024-01-31T12:00:00Z"}).json()
    assert j["unix"] == 1706702400 and j["iso"] == "2024-01-31T12:00:00Z"


def test_iso_without_z_is_utc():
    j = c.post("/data/timestamp", data={"value": "2024-01-31T12:00:00"}).json()
    assert j["iso"] == "2024-01-31T12:00:00Z"


def test_explicit_mode_iso():
    j = c.post("/data/timestamp", data={"value": "2024-01-31", "mode": "iso"}).json()
    assert j["iso"] == "2024-01-31T00:00:00Z"


def test_roundtrip():
    iso = c.post("/data/timestamp", data={"value": "1700000000"}).json()["iso"]
    back = c.post("/data/timestamp", data={"value": iso, "mode": "iso"}).json()
    assert back["unix"] == 1700000000


def test_bad_iso_400():
    assert c.post("/data/timestamp", data={"value": "not a date", "mode": "iso"}).status_code == 400


def test_bad_mode_400():
    assert c.post("/data/timestamp", data={"value": "1", "mode": "zz"}).status_code == 400


def test_mode_unix_non_numeric_400():
    # explicit unix mode with a non-integer is a clean 400, not a 500
    assert c.post("/data/timestamp", data={"value": "hello", "mode": "unix"}).status_code == 400
