"""Data transforms: CSV/TSV -> JSON, hashing, base64 encode/decode. Pure stdlib."""
import csv
import base64
import hashlib

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

router = APIRouter()


@router.post("/csv/to-json")
async def csv_to_json(file: UploadFile = File(...)) -> dict:
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample)
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(text.splitlines(), dialect=dialect)
    rows = [row for row in reader]
    return {"rows": len(rows), "columns": reader.fieldnames or [], "data": rows[:1000]}


@router.post("/data/hash")
async def data_hash(text: str = Form(""), file: UploadFile = File(None),
                    algorithms: str = Form("sha256")) -> dict:
    data = await file.read() if (file is not None and file.filename) else text.encode("utf-8")
    if not data:
        raise HTTPException(400, "send text= or a file")
    out = {}
    for a in [x.strip().lower() for x in algorithms.split(",") if x.strip()]:
        try:
            out[a] = hashlib.new(a, data).hexdigest()
        except ValueError:
            raise HTTPException(400, f"unknown algorithm: {a}")
    return {"hashes": out, "bytes": len(data)}


@router.post("/data/base64")
async def data_base64(text: str = Form(...), mode: str = Form("encode")) -> dict:
    mode = mode.lower()
    if mode == "encode":
        return {"base64": base64.b64encode(text.encode("utf-8")).decode("ascii")}
    if mode == "decode":
        try:
            return {"text": base64.b64decode(text, validate=True).decode("utf-8")}
        except Exception:  # noqa: BLE001
            raise HTTPException(400, "invalid base64 or not valid utf-8")
    raise HTTPException(400, "mode must be encode or decode")


@router.post("/data/base32")
async def data_base32(text: str = Form(...), mode: str = Form("encode")) -> dict:
    mode = mode.lower()
    if mode == "encode":
        return {"base32": base64.b32encode(text.encode("utf-8")).decode("ascii")}
    if mode == "decode":
        try:
            return {"text": base64.b32decode(text, casefold=True).decode("utf-8")}
        except Exception:  # noqa: BLE001
            raise HTTPException(400, "invalid base32 or not valid utf-8")
    raise HTTPException(400, "mode must be encode or decode")
