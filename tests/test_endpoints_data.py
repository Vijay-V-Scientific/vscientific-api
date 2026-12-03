from fastapi import FastAPI
from starlette.testclient import TestClient

from endpoints_data import router


def _client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_csv_to_json_parses_header_and_rows():
    r = _client().post("/csv/to-json", files={"file": ("d.csv", b"a,b\n1,2\n3,4\n", "text/csv")})
    assert r.status_code == 200
    b = r.json()
    assert b["rows"] == 2 and b["columns"] == ["a", "b"]
    assert b["data"][1] == {"a": "3", "b": "4"}


def test_csv_only_returns_first_1000_rows():
    rows = b"x\n" + b"\n".join(str(i).encode() for i in range(1200))
    r = _client().post("/csv/to-json", files={"file": ("d.csv", rows, "text/csv")})
    assert r.status_code == 200
    assert r.json()["rows"] == 1200
    assert len(r.json()["data"]) == 1000
