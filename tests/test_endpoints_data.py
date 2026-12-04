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


def test_hash_sha256_known_vector():
    r = _client().post("/data/hash", data={"text": "abc"})
    assert r.status_code == 200
    assert r.json()["hashes"]["sha256"] == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


def test_hash_multiple_algorithms():
    b = _client().post("/data/hash", data={"text": "hi", "algorithms": "md5,sha1,sha512"}).json()
    assert set(b["hashes"]) == {"md5", "sha1", "sha512"}


def test_hash_unknown_algorithm_400():
    assert _client().post("/data/hash", data={"text": "x", "algorithms": "foo"}).status_code == 400


def test_hash_empty_400():
    assert _client().post("/data/hash", data={}).status_code == 400


def test_base64_encode_decode_roundtrip():
    c = _client()
    enc = c.post("/data/base64", data={"text": "hi"}).json()["base64"]
    assert enc == "aGk="
    assert c.post("/data/base64", data={"text": enc, "mode": "decode"}).json()["text"] == "hi"


def test_base64_invalid_400():
    assert _client().post("/data/base64", data={"text": "!!!", "mode": "decode"}).status_code == 400


def test_base32_encode():
    assert _client().post("/data/base32", data={"text": "hi"}).json()["base32"] == "NBUQ===="


def test_base32_roundtrip():
    c = _client()
    enc = c.post("/data/base32", data={"text": "hello world"}).json()["base32"]
    dec = c.post("/data/base32", data={"text": enc, "mode": "decode"}).json()["text"]
    assert dec == "hello world"


def test_base32_decode_casefold():
    # b32decode with casefold=True accepts lowercase input
    assert _client().post("/data/base32", data={"text": "nbuq====", "mode": "decode"}).json()["text"] == "hi"


def test_base32_bad_mode_400():
    assert _client().post("/data/base32", data={"text": "x", "mode": "zz"}).status_code == 400


def test_base32_invalid_decode_400():
    assert _client().post("/data/base32", data={"text": "!!!!", "mode": "decode"}).status_code == 400
