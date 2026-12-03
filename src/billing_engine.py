"""The metering engine: capacity check, charge-on-success, and the billing
ASGI middleware. Nothing here touches HTTP routing; it only reads D1 and
decides whether a call may be served and then charges it after 2xx."""
import json

from plans import _COST, _KEYLESS, _period


async def _check(db, key, cost):
    """Decide capacity WITHOUT charging. Returns ('ok', bucket) or (reason, None).

    bucket is 'bundle' (monthly allowance) or 'credits' (permanent pay-as-you-go).
    The actual increment happens in _commit, only after the endpoint returns 2xx,
    so a malformed request that errors does not burn a credit.
    """
    row = await db.prepare("SELECT * FROM keys WHERE key=?").bind(key).first()
    if row is None:
        return "nokey", None
    if row.get("status") != "active":
        return "blocked", None
    p = _period()
    if row.get("period") != p:
        await db.prepare("UPDATE keys SET period=?, bundle_used=0 WHERE key=?").bind(p, key).run()
        row["bundle_used"] = 0
    if (row["plan_credits"] - row["bundle_used"]) >= cost:
        return "ok", "bundle"
    if (row.get("credit_balance") or 0) >= cost:
        return "ok", "credits"
    return "over", None


async def _commit(db, key, cost, bucket):
    src = "bundle" if bucket == "bundle" else "credits"
    if bucket == "bundle":
        await db.prepare(
            "UPDATE keys SET bundle_used=bundle_used+?, last_used_at=datetime('now') WHERE key=?"
        ).bind(cost, key).run()
    else:
        await db.prepare(
            "UPDATE keys SET credit_balance=credit_balance-?, last_used_at=datetime('now') WHERE key=?"
        ).bind(cost, key).run()
    await db.prepare("INSERT INTO calls_log(key,endpoint,cost,source) VALUES(?,?,?,?)").bind(key, "", cost, src).run()


async def _json(send, status, obj):
    payload = json.dumps(obj).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [[b"content-type", b"application/json"],
                            [b"content-length", str(len(payload)).encode()]]})
    await send({"type": "http.response.body", "body": payload})


class Billing:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        path = (scope.get("path") or "").rstrip("/") or "/"
        cost = _COST.get(path)
        if cost is None:
            return await self.app(scope, receive, send)
        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        key = headers.get("x-api-key") or headers.get("authorization", "").replace("Bearer ", "").strip()
        if not key:
            if path in _KEYLESS:
                return await self.app(scope, receive, send)
            return await _json(send, 401, {"error": "missing API key", "signup": "POST /key"})
        try:
            res, bucket = await _check(scope["env"].DB, key, cost)
        except Exception as e:  # noqa: BLE001
            return await _json(send, 500, {"error": f"billing check failed: {e}"})
        if res != "ok":
            code, body = {"nokey": (401, {"error": "unknown API key"}),
                          "blocked": (403, {"error": "account blocked"}),
                          "over": (429, {"error": "quota exceeded - top up credits"})}[res]
            return await _json(send, code, body)
        # Charge only if the endpoint actually succeeds (2xx): a malformed request
        # that returns 4xx is free.
        db = scope["env"].DB
        state = {"status": None, "done": False}

        async def send2(message):
            if message["type"] == "http.response.start":
                state["status"] = message["status"]
            elif message["type"] == "http.response.body":
                if not message.get("more_body", False) and not state["done"]:
                    state["done"] = True
                    if state["status"] is not None and state["status"] < 300:
                        try:
                            await _commit(db, key, cost, bucket)
                        except Exception:  # noqa: BLE001
                            pass
            await send(message)
        return await self.app(scope, receive, send2)
