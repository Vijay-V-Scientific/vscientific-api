from fastapi import FastAPI
from starlette.testclient import TestClient

from endpoints_text import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_text_stats_counts():
    b = _client().post("/text/stats", data={"text": "One two.\nThree four five!"}).json()
    assert b["words"] == 5
    assert b["sentences"] == 2
    assert b["lines"] == 2
    assert b["characters_no_space"] == len("Onetwo.\nThreefourfive!")


def test_text_stats_empty_string_is_422():
    # FastAPI's required Form(...) treats an empty text= value as missing.
    # Documents existing behaviour (the original monolith did the same).
    assert _client().post("/text/stats", data={"text": ""}).status_code == 422


def test_text_stats_whitespace_only_is_zero_words():
    b = _client().post("/text/stats", data={"text": "  "}).json()
    assert b["words"] == 0 and b["sentences"] == 0 and b["lines"] == 1
