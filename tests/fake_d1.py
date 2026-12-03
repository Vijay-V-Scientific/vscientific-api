"""In-memory stand-in for a Cloudflare D1 database, on top of sqlite3.

The API worker only ever uses a small slice of the D1 API:
    db.prepare(sql).bind(*args).first()   -> dict | None
    db.prepare(sql).bind(*args).run()     -> result (ignored by the app)
    db.prepare(sql).bind(*args).all()     -> list[dict]
and everything is awaited. sqlite3 uses the same '?' placeholders as D1, so
the real schema.sql loads unchanged and the real SQL the app runs executes for
real — this is not a mock that always says yes, it is a tiny async D1.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schema.sql"


class _Result:
    """Mimics the shape of a D1 `run()` result."""
    def __init__(self, changes=0, last_id=None):
        self.meta = {"changes": changes, "last_row_id": last_id}
        self.success = True


class _Stmt:
    def __init__(self, db, sql):
        self._db = db
        self._sql = sql
        self._args: tuple = ()

    def bind(self, *args):
        self._args = args
        return self

    async def first(self):
        cur = self._db.conn.execute(self._sql, self._args)
        row = cur.fetchone()
        return dict(row) if row is not None else None

    async def all(self):
        cur = self._db.conn.execute(self._sql, self._args)
        return [dict(r) for r in cur.fetchall()]

    async def run(self):
        cur = self._db.conn.execute(self._sql, self._args)
        self._db.conn.commit()
        return _Result(cur.rowcount, cur.lastrowid)


class FakeD1:
    """An async D1-compatible facade over an in-memory SQLite database."""

    def __init__(self, schema_sql: str | None = None):
        # TestClient runs the ASGI app in a separate thread, so the in-memory
        # connection must be allowed to cross threads. (Real D1 does not care.)
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(schema_sql if schema_sql is not None else SCHEMA_PATH.read_text())
        self.conn.commit()

    def prepare(self, sql: str) -> _Stmt:
        return _Stmt(self, sql)

    # --- synchronous conveniences for test setup/assertions (not part of D1) ---
    def exec(self, sql: str, *args):
        self.conn.execute(sql, args)
        self.conn.commit()

    def rows(self, sql: str, *args):
        cur = self.conn.execute(sql, args)
        return [dict(r) for r in cur.fetchall()]

    def one(self, sql: str, *args):
        cur = self.conn.execute(sql, args)
        row = cur.fetchone()
        return dict(row) if row is not None else None


class FakeEnv:
    """Stands in for the Cloudflare `env` object the worker is handed."""

    def __init__(self, DB: FakeD1, STRIPE_WEBHOOK_SECRET: str | None = None):
        self.DB = DB
        self.STRIPE_WEBHOOK_SECRET = STRIPE_WEBHOOK_SECRET
