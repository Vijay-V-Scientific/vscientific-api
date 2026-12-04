import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_text_tools import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_diff_changed():
    j = c.post("/text/diff", data={"left": "a\nb\nc", "right": "a\nB\nc"}).json()
    assert j["changed"] is True and j["added"] == 1 and j["removed"] == 1


def test_diff_unchanged():
    j = c.post("/text/diff", data={"left": "same", "right": "same"}).json()
    assert j["changed"] is False and j["diff"] == ""


def test_diff_context_mode():
    j = c.post("/text/diff", data={"left": "a", "right": "b",
 "mode": "context"}).json()
    assert j["mode"] == "context" and j["changed"] is True


def test_diff_bad_mode_400():
    assert c.post("/text/diff", data={"left": "a", "right": "b",
 "mode": "zz"}).status_code == 400


def test_diff_too_long_400():
    assert c.post("/text/diff", data={"left": "x" * 21000,
 "right": "y"}).status_code == 400


def test_transliterate_folds_accents_and_drops_dashes():
    j = c.post("/text/transliterate", data={"text": "naïve"}).json()
    assert j["text"] == "naive" and j["changed"] is True


def test_transliterate_expands_ligature():
    j = c.post("/text/transliterate", data={"text": "ﬁne"}).json()
    assert j["text"] == "fine"


def test_transliterate_plain_unchanged():
    j = c.post("/text/transliterate", data={"text": "hello"}).json()
    assert j["changed"] is False and j["text"] == "hello"


def test_transliterate_too_long_400():
    assert c.post("/text/transliterate", data={"text": "x" * 21000}).status_code == 400
