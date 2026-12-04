import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_ops import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_json_pretty():
    j = c.post("/data/json", data={"text": '{"a":1,"b":[2,3]}', "mode": "pretty"}).json()
    assert j["valid"] is True
    assert j["json"].startswith("{\n  \"a\": 1")  # indented


def test_json_minify():
    j = c.post("/data/json", data={"text": '{ "a" : 1 }', "mode": "minify"}).json()
    assert j["json"] == '{"a":1}'


def test_json_validate_type():
    j = c.post("/data/json", data={"text": "[1,2,3]", "mode": "validate"}).json()
    assert j["valid"] is True and j["type"] == "list"


def test_json_invalid_400():
    r = c.post("/data/json", data={"text": "{bad}", "mode": "validate"})
    assert r.status_code == 400


def test_json_bad_mode_400():
    assert c.post("/data/json", data={"text": "{}", "mode": "zzz"}).status_code == 400


def test_url_encode():
    assert c.post("/data/url", data={"text": "a b&c=d", "mode": "encode"}).json()["url"] == "a%20b%26c%3Dd"


def test_url_decode():
    assert c.post("/data/url", data={"text": "a%20b", "mode": "decode"}).json()["text"] == "a b"


def test_url_params():
    j = c.post("/data/url", data={"text": "?x=1&y=two", "mode": "params"}).json()
    assert j["params"] == [{"key": "x", "value": "1"}, {"key": "y", "value": "two"}]


def test_url_build():
    assert c.post("/data/url", data={"text": "x=1&y=2", "mode": "build"}).json()["url"] == "x=1&y=2"


def test_url_bad_mode_400():
    assert c.post("/data/url", data={"text": "x", "mode": "zzz"}).status_code == 400
