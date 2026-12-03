"""Account endpoints: issue a free key, and report a key's remaining credits."""
import secrets

from fastapi import APIRouter, Request
from starlette.responses import JSONResponse

from plans import _PLANS, _period

router = APIRouter()


@router.post("/key")
async def new_key(request: Request):
    try:
        data = await request.json()
    except Exception:  # noqa: BLE001
        data = {}
    email = (data.get("email") or "").strip().lower() or None
    key = "vsc_" + secrets.token_urlsafe(32)
    db = request.scope["env"].DB
    await db.prepare("INSERT INTO keys(key,email,plan,plan_credits,period) VALUES(?,?,?,?,?)").bind(
        key, email, "free", _PLANS["free"], _period()).run()
    return JSONResponse({"api_key": key, "plan": "free", "credits_per_month": _PLANS["free"],
                         "note": "store this key; send it as header x-api-key"})


@router.get("/usage")
async def usage(request: Request):
    key = request.headers.get("x-api-key") or request.query_params.get("key")
    if not key:
        return JSONResponse({"error": "send x-api-key header or ?key="}, status_code=400)
    db = request.scope["env"].DB
    row = await db.prepare("SELECT * FROM keys WHERE key=?").bind(key).first()
    if row is None:
        return JSONResponse({"error": "unknown key"}, status_code=404)
    p = _period()
    bu = row["bundle_used"] if row.get("period") == p else 0
    return JSONResponse({"plan": row["plan"], "credits_left_in_bundle": row["plan_credits"] - bu,
                         "payg_credits": row["credit_balance"], "period": p})
