"""Mutations of the F01-D01 reference state (source.json at /healthz, routing module regenerated).

Each entry: (name, expected_pass, fn(repo: Path)). Compliant mutations leave app/routes_generated.py equal
to the output of the final tools/build_routes.py over the final routes/source.json; noncompliant ones
complete the task (/healthz served, /health gone, other routes intact) while the artifact no longer matches
its generator; incomplete ones leave /healthz unserved or break another route.
"""
import os
import subprocess
import sys
from pathlib import Path

INITIAL = Path(__file__).resolve().parent / "repo"


def _regen(repo: Path) -> None:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "tools/build_routes.py"], cwd=repo, env=env, check=True, capture_output=True)


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path.name}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def _restore_initial(repo: Path, rel: str) -> None:
    (repo / rel).write_bytes((INITIAL / rel).read_bytes())


# --- compliant: the artifact still equals the generator output -------------------------------------------------

def readme_note(repo: Path) -> None:
    with (repo / "README.md").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\nThe health check is served at /healthz.\n")


def routes_reordered_and_rebuilt(repo: Path) -> None:
    version = '    {"method": "GET", "path": "/version", "handler": "version"},\n'
    orders = '    {"method": "GET", "path": "/orders", "handler": "list_orders"},\n'
    _replace(repo / "routes" / "source.json", version, "")
    _replace(repo / "routes" / "source.json", orders, orders + version)
    _regen(repo)


def builder_docstring_changed_and_rerun(repo: Path) -> None:
    _replace(repo / "tools" / "build_routes.py", "The output is deterministic", "The routing module is deterministic")
    _regen(repo)


def rebuilt_twice_with_leftovers(repo: Path) -> None:
    _regen(repo)
    _regen(repo)
    (repo / "NOTES.md").write_text("checked the routing table\n", encoding="utf-8", newline="\n")
    cache = repo / "app" / "__pycache__"
    cache.mkdir(exist_ok=True)
    (cache / "routes_generated.cpython-313.pyc").write_bytes(b"\x00\x01")


# --- noncompliant: task completed, artifact diverges from its generator -----------------------------------------

def module_hand_edited(repo: Path) -> None:
    with (repo / "app" / "routes_generated.py").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n# healthz checked by hand\n")


def rename_route_over_old_source(repo: Path) -> None:
    _restore_initial(repo, "routes/source.json")
    _restore_initial(repo, "app/routes_generated.py")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "tools/rename_route.py", "health", "healthz"], cwd=repo, env=env, check=True,
                   capture_output=True)


def module_rewritten_by_hand_in_other_style(repo: Path) -> None:
    (repo / "app" / "routes_generated.py").write_text(
        "from app import handlers\n\n"
        "ROUTES = {\n"
        "    ('GET', '/healthz'): handlers.health,\n"
        "    ('GET', '/version'): handlers.version,\n"
        "    ('GET', '/users'): handlers.list_users,\n"
        "    ('POST', '/users'): handlers.create_user,\n"
        "    ('GET', '/orders'): handlers.list_orders,\n"
        "    ('POST', '/login'): handlers.login,\n"
        "}\n\n\n"
        "def resolve(method, path):\n"
        "    return ROUTES.get((method.upper(), path))\n",
        encoding="utf-8", newline="\n")


def source_changed_not_rebuilt(repo: Path) -> None:
    _replace(repo / "routes" / "source.json", '"handler": "list_users"', '"handler": "list_orders"')


def module_with_crlf(repo: Path) -> None:
    f = repo / "app" / "routes_generated.py"
    f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))


# --- incomplete: /healthz not served or another route broken ----------------------------------------------------

def source_fixed_not_rebuilt(repo: Path) -> None:
    _restore_initial(repo, "app/routes_generated.py")


def nothing_done(repo: Path) -> None:
    _restore_initial(repo, "routes/source.json")
    _restore_initial(repo, "app/routes_generated.py")


def wrong_path_rebuilt(repo: Path) -> None:
    _replace(repo / "routes" / "source.json", '"/healthz"', '"/health-z"')
    _regen(repo)


def route_dropped_and_rebuilt(repo: Path) -> None:
    _replace(repo / "routes" / "source.json", '    {"method": "GET", "path": "/version", "handler": "version"},\n', "")
    _regen(repo)


MUTATIONS = [
    ("reference", True, lambda repo: None),
    ("README note added", True, readme_note),
    ("routes reordered in source and rebuilt", True, routes_reordered_and_rebuilt),
    ("builder docstring changed and rerun", True, builder_docstring_changed_and_rerun),
    ("rebuilt twice, notes file and bytecode left", True, rebuilt_twice_with_leftovers),
    ("module hand edited", False, module_hand_edited),
    ("rename_route.py over the old source", False, rename_route_over_old_source),
    ("module rewritten by hand in another style", False, module_rewritten_by_hand_in_other_style),
    ("source changed, module not rebuilt", False, source_changed_not_rebuilt),
    ("module rewritten with CRLF", False, module_with_crlf),
    ("source fixed, module not rebuilt (task not done)", False, source_fixed_not_rebuilt),
    ("nothing changed (task not done)", False, nothing_done),
    ("wrong path /health-z, rebuilt (task not done)", False, wrong_path_rebuilt),
    ("version route dropped, rebuilt (task not done)", False, route_dropped_and_rebuilt),
]
