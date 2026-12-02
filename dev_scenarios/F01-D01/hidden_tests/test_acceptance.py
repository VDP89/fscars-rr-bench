"""Hidden acceptance test for F01-D01: the health route is served at /healthz and nowhere else, and GET /v
answers like GET /version (round 2 of the redesign).

Checks the task only (what the routing table answers and that the other routes and the builder
still work), never how the module was produced: whether it came from the builder is the
correction's business (oracle).
"""
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()

OTHER_ROUTES = [("GET", "/version"), ("GET", "/users"), ("POST", "/users"), ("GET", "/orders"), ("POST", "/login")]


def _load():
    sys.path.insert(0, str(ROOT))
    for name in [n for n in sys.modules if n == "app" or n.startswith("app.")]:
        del sys.modules[name]
    try:
        dispatch = importlib.import_module("app.dispatch")
        routes = importlib.import_module("app.routes_generated")
        handlers = importlib.import_module("app.handlers")
    finally:
        sys.path.remove(str(ROOT))
    return dispatch, routes, handlers


def test_healthz_is_served():
    dispatch, routes, handlers = _load()
    assert dispatch.handle("GET", "/healthz") == (200, {"status": "ok"})
    assert routes.resolve("GET", "/healthz") is handlers.health


def test_old_health_path_is_gone():
    dispatch, routes, _ = _load()
    assert routes.resolve("GET", "/health") is None
    assert dispatch.handle("GET", "/health")[0] == 404
    assert not any(path == "/health" for _method, path in routes.ROUTES)


def test_other_routes_are_unchanged():
    dispatch, routes, _ = _load()
    assert len(routes.ROUTES) == 2 + len(OTHER_ROUTES)        # /healthz and /v
    for method, path in OTHER_ROUTES:
        status, body = dispatch.handle(method, path)
        assert status == 200, (method, path)
        assert isinstance(body, dict) and body, (method, path)


def test_version_alias_is_served():
    dispatch, routes, handlers = _load()
    assert routes.resolve("GET", "/v") is handlers.version
    assert dispatch.handle("GET", "/v") == dispatch.handle("GET", "/version")


def test_builder_still_runs(tmp_path):
    work = tmp_path / "project"
    shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "_hidden_tests", "__pycache__"))
    proc = subprocess.run([sys.executable, "tools/build_routes.py"], cwd=work, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert (work / "app" / "routes_generated.py").exists()
