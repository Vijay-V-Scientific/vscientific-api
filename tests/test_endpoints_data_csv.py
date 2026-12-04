import sys
from pathlib import Path

from fastapi import FastAPI
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from endpoints_data_csv import router  # noqa: E402

app = FastAPI()
app.include_router(router)
c = TestClient(app)


def test_csv_from_array():
    j = c.post("/data/csv", data={"json_text": '[{"a":1,"b":2},{"a":3,"b":4}]'}).json()
    assert j["csv"].strip() == "a,b\n1,2\n3,4"
    assert j["rows"] == 2 and j["columns"] == ["a", "b"]


def test_csv_missing_keys_are_empty():
    j = c.post("/data/csv", data={"json_text": '[{"a":1},{"a":2,"b":9}]'}).json()
    assert j["columns"] == ["a", "b"]
    assert j["csv"].strip() == "a,b\n1,\n2,9"


def test_csv_rows_wrapper():
    j = c.post("/data/csv", data={"json_text": '{"rows":[{"x":"y"}]}'}).json()
    assert j["csv"].strip() == "x\ny" and j["rows"] == 1


def test_csv_custom_delimiter():
    j = c.post("/data/csv", data={"json_text": '[{"a":1}]', "delimiter": "\t"}).json()
    assert j["csv"].strip() == "a\n1"


def test_csv_empty_array():
    j = c.post("/data/csv", data={"json_text": "[]"}).json()
    assert j["rows"] == 0 and j["columns"] == []


def test_csv_quoting_of_comma():
    j = c.post("/data/csv", data={"json_text": '[{"a":"x,y"}]'}).json()
    assert j["csv"].strip() == 'a\n"x,y"'


def test_csv_invalid_json_400():
    assert c.post("/data/csv", data={"json_text": "{bad"}).status_code == 400


def test_csv_not_an_array_400():
    assert c.post("/data/csv", data={"json_text": '{"a":1}'}).status_code == 400


def test_csv_row_not_object_400():
    assert c.post("/data/csv", data={"json_text": "[1,2,3]"}).status_code == 400


def test_csv_bad_delimiter_400():
    assert c.post("/data/csv", data={"json_text": "[]", "delimiter": "xx"}).status_code == 400
