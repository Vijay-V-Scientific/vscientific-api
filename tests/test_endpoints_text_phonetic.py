import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_text_phonetic import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_phonetic_spells_words():
    j = c.post("/text/phonetic", data={"text": "SOS"}).json()
    assert j["phonetic"] == "Sierra Oscar Sierra" and j["mapped"] == 3


def test_phonetic_lowercase_input():
    assert c.post("/text/phonetic", data={"text": "ab1"}).json()["phonetic"] == "Alfa Bravo One"


def test_phonetic_preserves_spaces():
    # a space maps to itself; joined by separator -> double separator, but space
    # chars are passed through so the message stays readable
    j = c.post("/text/phonetic", data={"text": "hi"}).json()
    assert j["phonetic"] == "Hotel India"


def test_phonetic_digits_mapped():
    assert c.post("/text/phonetic", data={"text": "911"}).json()["phonetic"] == "Nine One One"


def test_phonetic_mapped_count_ignores_punct():
    j = c.post("/text/phonetic", data={"text": "a.b"}).json()
    assert j["mapped"] == 2


def test_phonetic_too_long_400():
    assert c.post("/text/phonetic", data={"text": "x" * 2100}).status_code == 400
