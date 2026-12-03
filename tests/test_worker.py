"""The Cloudflare entrypoint is a thin shim; test its wiring by stubbing the
workerd-only `workers`/`asgi`/`js` modules that aren't importable off-runtime."""
import sys
import types
import asyncio
import importlib
import importlib.util
from pathlib import Path


def test_worker_fetch_forwards_app_js_object_and_env(monkeypatch):
    calls = {}

    workers_mod = types.ModuleType("workers")

    class WorkerEntrypoint:  # minimal stand-in for the runtime base class
        def __init__(self, *a, **k):
            pass
    workers_mod.WorkerEntrypoint = WorkerEntrypoint

    asgi_mod = types.ModuleType("asgi")

    async def fake_fetch(app, js_object, env):
        calls["app"], calls["js_object"], calls["env"] = app, js_object, env
        return "ASGI_RESPONSE"
    asgi_mod.fetch = fake_fetch

    monkeypatch.setitem(sys.modules, "workers", workers_mod)
    monkeypatch.setitem(sys.modules, "asgi", asgi_mod)

    src = Path(__file__).resolve().parents[1] / "src" / "worker.py"
    spec = importlib.util.spec_from_file_location("worker_shim", src)
    worker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)

    inst = worker.Default()
    inst.env = "MY_ENV"

    class Req:
        js_object = "MY_JSOBJ"

    result = asyncio.run(inst.fetch(Req()))
    from main import app
    assert result == "ASGI_RESPONSE"
    assert calls["app"] is app
    assert calls["js_object"] == "MY_JSOBJ"
    assert calls["env"] == "MY_ENV"
