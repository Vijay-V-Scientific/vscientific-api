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


def test_text_keywords_counts_and_orders():
    k = _client().post("/text/keywords", data={"text": "cat dog cat bird cat"}).json()["keywords"]
    assert k[0] == {"word": "cat", "count": 3}
    assert {x["word"] for x in k} == {"cat", "dog", "bird"}


def test_text_keywords_ignores_stopwords():
    k = _client().post("/text/keywords", data={"text": "the and of things"}).json()["keywords"]
    assert [x["word"] for x in k] == ["things"]


def test_text_case_modes():
    c = _client()
    assert c.post("/text/case", data={"text": "hello big world", "mode": "upper"}).json()["result"] == "HELLO BIG WORLD"
    assert c.post("/text/case", data={"text": "Hello Big World", "mode": "snake"}).json()["result"] == "hello_big_world"
    assert c.post("/text/case", data={"text": "Hello Big World", "mode": "kebab"}).json()["result"] == "hello-big-world"


def test_text_case_unknown_400():
    assert _client().post("/text/case", data={"text": "x", "mode": "nope"}).status_code == 400


def test_text_sentiment_polarity():
    c = _client()
    pos = c.post("/text/sentiment", data={"text": "great love awesome good"}).json()
    neg = c.post("/text/sentiment", data={"text": "terrible awful hate broken"}).json()
    neu = c.post("/text/sentiment", data={"text": "the table is here"}).json()
    assert pos["label"] == "positive" and pos["score"] == 1.0
    assert neg["label"] == "negative" and neg["score"] == -1.0
    assert neu["label"] == "neutral" and neu["score"] == 0.0
