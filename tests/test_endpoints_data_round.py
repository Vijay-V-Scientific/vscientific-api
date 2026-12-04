import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_round import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_round_decimals_half_up():
    # Decimal parsing means 2.675 is exact and half-up gives 2.68
    j = c.post("/data/round", data={"value": "2.675", "digits": "2"}).json()
    assert j["result"] == "2.68" and j["float"] == 2.68


def test_round_preserves_trailing_zeros():
    j = c.post("/data/round", data={"value": "1.5", "digits": "2"}).json()
    assert j["result"] == "1.50"


def test_round_half_up_positive_negative():
    assert c.post("/data/round", data={"value": "0.5"}).json()["result"] == "1"
    assert c.post("/data/round", data={"value": "-0.5"}).json()["result"] == "-1"


def test_round_is_integer_flag():
    assert c.post("/data/round", data={"value": "50"}).json()["is_integer"] is True
    assert c.post("/data/round", data={"value": "2.675", "digits": "2"}).json()["is_integer"] is False


def test_round_significant():
    j = c.post("/data/round", data={"value": "1234", "mode": "significant", "digits": "2"}).json()
    assert j["result"] == "1200"
    j = c.post("/data/round", data={"value": "1234", "mode": "significant", "digits": "3"}).json()
    assert j["result"] == "1230"
    j = c.post("/data/round", data={"value": "0.001234", "mode": "significant", "digits": "2"}).json()
    assert j["result"] == "0.0012"


def test_round_significant_zero():
    assert c.post("/data/round", data={"value": "0", "mode": "significant", "digits": "3"}).json()["result"] == "0"


def test_round_multiple():
    assert c.post("/data/round", data={"value": "12", "mode": "multiple", "multiple": "5"}).json()["result"] == "10"
    assert c.post("/data/round", data={"value": "13", "mode": "multiple", "multiple": "5"}).json()["result"] == "15"


def test_round_bad_value_400():
    assert c.post("/data/round", data={"value": "abc"}).status_code == 400


def test_round_zero_multiple_400():
    assert c.post("/data/round", data={"value": "1", "mode": "multiple", "multiple": "0"}).status_code == 400


def test_round_bad_digits_400():
    assert c.post("/data/round", data={"value": "1", "digits": "-1"}).status_code == 400
    assert c.post("/data/round", data={"value": "1", "mode": "significant", "digits": "0"}).status_code == 400


def test_round_bad_mode_400():
    assert c.post("/data/round", data={"value": "1", "mode": "zz"}).status_code == 400
