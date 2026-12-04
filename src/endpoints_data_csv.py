"""CSV builder: JSON records -> CSV text. Completes the /csv/to-json pair.

Pure stdlib. Input is a JSON array of objects (or an object with a "rows"
key). All keys across the records become columns; missing values are empty.
"""
import csv
import io
import json

from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_MAX_ROWS = 5000


@router.post("/data/csv")
async def data_to_csv(json_text: str = Form(...), delimiter: str = Form(",")) -> dict:
    if len(delimiter) != 1:
        raise HTTPException(400, "delimiter must be a single character")
    try:
        obj = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise HTTPException(400, f"invalid JSON: {exc.msg}")
    if isinstance(obj, dict):
        obj = obj.get("rows")
    if not isinstance(obj, list):
        raise HTTPException(400, 'expected a JSON array of objects (or {"rows": [...]})')
    if any(not isinstance(r, dict) for r in obj):
        raise HTTPException(400, "every row must be an object")
    if len(obj) > _MAX_ROWS:
        raise HTTPException(400, f"too many rows (max {_MAX_ROWS})")
    # column order: first-seen across all records
    fields = list(dict.fromkeys(k for row in obj for k in row.keys()))
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, delimiter=delimiter,
                       extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for row in obj:
        w.writerow({k: row.get(k, "") for k in fields})
    out = buf.getvalue()
    return {"csv": out, "rows": len(obj), "columns": fields,
            "bytes": len(out.encode("utf-8"))}
