"""Data-format endpoints: CSV/TSV to JSON (and, later, hashing, ids, encoding)."""
import csv

from fastapi import APIRouter, File, UploadFile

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
