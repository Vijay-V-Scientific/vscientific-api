import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_text_titlecase import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_title_basic():
    j = c.post("/text/titlecase", data={"text": "the art of war"}).json()
    assert j["title"] == "The Art of War" and j["words"] == 4


def test_small_word_first_and_last_capitalised():
    # "of" first and "men" last are capitalised; "and" in the middle is not
    assert c.post("/text/titlecase", data={"text": "of mice and men"}).json()["title"] == "Of Mice and Men"


def test_camelcase_preserved():
    j = c.post("/text/titlecase", data={"text": "the iPhone case"}).json()
    assert j["title"] == "The iPhone Case"


def test_single_word():
    assert c.post("/text/titlecase", data={"text": "hello"}).json()["title"] == "Hello"


def test_all_lowercase_input():
    assert c.post("/text/titlecase", data={"text": "A TALE OF TWO CITIES"}).json()["title"] != "A tale of two cities"


def test_empty_text_rejected():
    # empty string is treated as a missing required field -> FastAPI 422
    assert c.post("/text/titlecase", data={"text": ""}).status_code == 422


def test_whitespace_only():
    j = c.post("/text/titlecase", data={"text": "   "}).json()
    assert j["title"] == "" and j["words"] == 0


def test_too_long_400():
    assert c.post("/text/titlecase", data={"text": "x" * 5001}).status_code == 400
