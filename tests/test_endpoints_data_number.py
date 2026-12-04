import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_number import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_roman_basic():
    assert c.post("/data/roman", data={"n": "1994"}).json()["roman"] == "MCMXCIV"


def test_roman_small():
    assert c.post("/data/roman", data={"n": "4"}).json()["roman"] == "IV"
    assert c.post("/data/roman", data={"n": "3999"}).json()["roman"] == "MMMCMXCIX"


def test_roman_out_of_range_400():
    assert c.post("/data/roman", data={"n": "0"}).status_code == 400
    assert c.post("/data/roman", data={"n": "4000"}).status_code == 400


def test_words_zero_and_small():
    assert c.post("/data/number-words", data={"n": "0"}).json()["words"] == "zero"
    assert c.post("/data/number-words", data={"n": "42"}).json()["words"] == "forty-two"


def test_words_large():
    j = c.post("/data/number-words", data={"n": "1234567"}).json()
    assert j["words"] == ("one million two hundred thirty-four thousand "
 "five hundred sixty-seven")


def test_words_negative():
    assert c.post("/data/number-words", data={"n": "-7"}).json()["words"] == "negative seven"


def test_words_out_of_range_400():
    assert c.post("/data/number-words", data={"n": "99999999999"}).status_code == 400
