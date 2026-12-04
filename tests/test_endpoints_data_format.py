import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_format import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_bytes_humanize_kib():
    j = c.post("/data/bytes", data={"mode": "humanize", "value": "1536"}).json()
    assert j["bytes"] == 1536 and j["human"] == "1.50 KiB"


def test_bytes_humanize_small():
    assert c.post("/data/bytes", data={"mode": "humanize", "value": "512"}).json()["human"] == "512 B"


def test_bytes_parse_kib():
    assert c.post("/data/bytes", data={"mode": "parse", "value": "1.5 KiB"}).json()["bytes"] == 1536


def test_bytes_parse_raw():
    assert c.post("/data/bytes", data={"mode": "parse", "value": "2048"}).json()["bytes"] == 2048


def test_bytes_parse_mb():
    # MB treated as binary (MiB) = 1048576
    assert c.post("/data/bytes", data={"mode": "parse", "value": "1 MB"}).json()["bytes"] == 1048576


def test_bytes_humanize_negative_400():
    assert c.post("/data/bytes", data={"mode": "humanize", "value": "-1"}).status_code == 400


def test_bytes_bad_mode_400():
    assert c.post("/data/bytes", data={"mode": "zz", "value": "1"}).status_code == 400


def test_duration_basic():
    j = c.post("/data/duration", data={"seconds": "3725"}).json()
    assert j["parts"] == {"days": 0, "hours": 1, "minutes": 2, "seconds": 5}
    assert j["human"] == "1 hour 2 minutes 5 seconds"


def test_duration_days_and_singular():
    j = c.post("/data/duration", data={"seconds": "86401"}).json()
    assert j["parts"]["days"] == 1 and j["parts"]["seconds"] == 1
    assert j["human"] == "1 day 1 second"


def test_duration_zero():
    assert c.post("/data/duration", data={"seconds": "0"}).json()["human"] == "0 seconds"


def test_duration_negative_400():
    assert c.post("/data/duration", data={"seconds": "-5"}).status_code == 400
