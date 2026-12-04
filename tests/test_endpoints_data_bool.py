import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_bool import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_bool_true_words():
    for v in ("yes", "true", "TRUE", "on", "1", "y", "enabled"):
        j = c.post("/data/bool", data={"value": v}).json()
        assert j["value"] is True and j["kind"] == "true", v


def test_bool_false_words():
    for v in ("no", "false", "off", "0", "N", "disabled"):
        j = c.post("/data/bool", data={"value": v}).json()
        assert j["value"] is False and j["kind"] == "false", v


def test_bool_strips_whitespace():
    assert c.post("/data/bool", data={"value": "  On  "}).json()["value"] is True


def test_bool_unknown_400():
    assert c.post("/data/bool", data={"value": "maybe"}).status_code == 400


def test_bool_empty_400():
    assert c.post("/data/bool", data={"value": "  "}).status_code == 400
