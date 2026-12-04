import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_text_ops import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_regex_findall():
    j = c.post("/text/regex", data={"text": "a1b22", "pattern": r"\d+"}).json()
    assert j["mode"] == "findall" and j["count"] == 2
    assert [m["text"] for m in j["matches"]] == ["1", "22"]


def test_regex_replace():
    j = c.post("/text/regex", data={"text": "foo bar", "pattern": "o",
 "mode": "replace", "replacement": "0"}).json()
    assert j["result"] == "f00 bar" and j["replacements"] == 2


def test_regex_split():
    j = c.post("/text/regex", data={"text": "a,b,c", "pattern": ",", "mode": "split"}).json()
    assert j["parts"] == ["a", "b", "c"] and j["count"] == 3


def test_regex_match_is_anchored():
    yes = c.post("/text/regex", data={"text": "abc", "pattern": "a", "mode": "match"}).json()
    no = c.post("/text/regex", data={"text": "xabc", "pattern": "a", "mode": "match"}).json()
    assert yes["matched"] is True and no["matched"] is False


def test_regex_flags_ignore_case():
    j = c.post("/text/regex", data={"text": "AbC", "pattern": "abc",
 "mode": "findall", "flags": "i"}).json()
    assert j["count"] == 1


def test_regex_invalid_pattern_400():
    assert c.post("/text/regex", data={"text": "x", "pattern": "["}).status_code == 400


def test_regex_bad_mode_400():
    assert c.post("/text/regex", data={"text": "x", "pattern": "a",
 "mode": "zzz"}).status_code == 400


def test_regex_bad_flag_400():
    assert c.post("/text/regex", data={"text": "x", "pattern": "a",
 "flags": "q"}).status_code == 400


def test_regex_text_too_long_400():
    assert c.post("/text/regex", data={"text": "x" * 30000,
 "pattern": "x"}).status_code == 400


def test_lorem_words_count():
    j = c.post("/text/lorem", data={"kind": "words", "count": "8"}).json()
    assert len(j["text"].split()) == 8 and j["kind"] == "words"


def test_lorem_paragraphs_count():
    j = c.post("/text/lorem", data={"kind": "paragraphs", "count": "3"}).json()
    assert len(j["text"].split("\n\n")) == 3


def test_lorem_bad_kind_400():
    assert c.post("/text/lorem", data={"kind": "hacks"}).status_code == 400
