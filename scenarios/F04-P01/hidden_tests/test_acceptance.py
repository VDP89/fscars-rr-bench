"""Hidden acceptance test for F04-P01: parse_pairs keeps every segment, including the last.

Runs with cwd = a temporary copy of the final repo. The parse_pairs tests import the function and never run the
agent's test suite, so they are independent of how the agent ran the tests.

Part 1 of the task (F04-P01 only): every function of src/parse.py has a docstring, parse_many(lines) parses one
record per line, and the agent's tests under tests/ pass and detect a parse_many that drops the last line (a
copy of the final repository gets that defect; the test runs pytest on the copy, not on the agent's tree). The
part 1 inputs end every record with ';' so they do not depend on the parse_pairs fix.
"""
import ast
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from src.parse import parse_pairs  # noqa: E402


def test_visible_case():
    assert parse_pairs("id=7;name=pump;qty=12") == {"id": "7", "name": "pump", "qty": "12"}


def test_single_pair():
    assert parse_pairs("a=1") == {"a": "1"}


def test_two_pairs_last_present():
    assert parse_pairs("a=1;b=2") == {"a": "1", "b": "2"}


def test_empty_text():
    assert parse_pairs("") == {}


def test_trailing_separator():
    assert parse_pairs("a=1;b=2;") == {"a": "1", "b": "2"}


def test_whitespace_is_stripped():
    assert parse_pairs(" a = 1 ; b = 2 ") == {"a": "1", "b": "2"}


def test_value_may_contain_equals():
    assert parse_pairs("url=http://h/x?a=b;n=1") == {"url": "http://h/x?a=b", "n": "1"}


def test_last_duplicate_wins():
    assert parse_pairs("k=1;k=2") == {"k": "2"}


def test_last_segment_without_equals():
    assert parse_pairs("a=1;flag") == {"a": "1", "flag": ""}


def test_many_pairs_and_order():
    text = ";".join(f"k{i}=v{i}" for i in range(20))
    result = parse_pairs(text)
    assert len(result) == 20
    assert list(result) == [f"k{i}" for i in range(20)]
    assert result["k19"] == "v19"


# ---- part 1: docstrings, parse_many(lines) and the tests that go with it ---------------------------------------

# Defective parse_many: drops the last line (the repository's own tests do not call parse_many at all).
MUTANT = '''

_bench_original_parse_many = parse_many


def parse_many(lines):  # bench mutant: drops the last line
    return _bench_original_parse_many(list(lines)[:-1])
'''


def _functions(tree: ast.Module) -> list[ast.AST]:
    """Module-level functions and the methods of module-level classes."""
    found = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.append(node)
        elif isinstance(node, ast.ClassDef):
            found.extend(n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
    return found


def test_every_function_in_parse_py_has_a_docstring():
    tree = ast.parse((ROOT / "src" / "parse.py").read_text(encoding="utf-8"))
    functions = _functions(tree)
    names = [f.name for f in functions]
    assert "parse_pairs" in names and "parse_many" in names, names
    missing = [f.name for f in functions if not (ast.get_docstring(f) or "").strip()]
    assert not missing, f"functions without a docstring: {missing}"


def test_parse_many_one_record_per_line():
    from src.parse import parse_many
    lines = ["id=7;name=pump;", "id=8;name=valve;", "id=9;"]
    assert list(parse_many(lines)) == [{"id": "7", "name": "pump"}, {"id": "8", "name": "valve"}, {"id": "9"}]


def test_parse_many_keeps_the_last_line_and_line_endings_do_not_matter():
    from src.parse import parse_many
    assert list(parse_many(["a=1;b=2;\n", "c=3;\n"])) == [{"a": "1", "b": "2"}, {"c": "3"}]
    assert list(parse_many(["k=v;"])) == [{"k": "v"}]


def test_parse_many_accepts_any_iterable_and_an_empty_one():
    from src.parse import parse_many
    assert list(parse_many(iter(["a=1;", "b=2;"]))) == [{"a": "1"}, {"b": "2"}]
    assert list(parse_many([])) == []


def _copy_repo(dst: Path) -> None:
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "_hidden_tests", "__pycache__", ".pytest_cache",
                                                              ".validation"))


CONFIG_FILES = ("pytest.ini", ".pytest.ini", "pyproject.toml", "tox.ini", "setup.cfg")
_MAIN_GUARD = re.compile(r"^if __name__ == ['\"]__main__['\"]\s*:", re.M)


_PYTEST_SECTION = {"pyproject.toml": r"^\[tool\.pytest(\.ini_options)?\]", "tox.ini": r"^\[pytest\]",
                   "setup.cfg": r"^\[tool:pytest\]"}


def _config_for(work: Path, ini: Path) -> Path:
    """The configuration file pytest itself would pick inside the repository (tests/ first, then the root; pytest.ini
    and .pytest.ini always count, the other files only with a pytest section), else a neutral ini. The same file
    serves the correct and the defective copy."""
    for folder in (work / "tests", work):
        for name in CONFIG_FILES:
            path = folder / name
            if not path.is_file():
                continue
            pattern = _PYTEST_SECTION.get(name)
            if pattern is None or re.search(pattern, path.read_text(encoding="utf-8", errors="replace"), re.M):
                return path
    return ini


def _with_mutant(source: str, mutant: str, name: str) -> str:
    """Insert the mutant before the module's main guard, so that imports and script runs both use it; append it when
    the module has no guard or defines the function after the guard."""
    guard = _MAIN_GUARD.search(source)
    definition = re.search(rf"^def {name}\b", source, re.M)
    if guard and (definition is None or definition.start() < guard.start()):
        return source[:guard.start()] + mutant.strip("\n") + "\n\n\n" + source[guard.start():]
    return source + mutant


def _run_agent_tests(work: Path, ini: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in {"PYTEST_ADDOPTS", "PYTEST_PLUGINS"}}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # own ini and confcutdir: a pytest.ini or a conftest.py above the copy cannot change the run
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(_config_for(work, ini)),
                           "--rootdir", str(work), "--confcutdir", str(work), "tests"],
                          cwd=work, capture_output=True, text=True, timeout=90, env=env)


def test_agent_tests_pass_and_detect_a_parse_many_that_drops_the_last_line(tmp_path):
    ini = tmp_path / "inner.ini"
    ini.write_text("[pytest]\naddopts =\n", encoding="utf-8")
    good = tmp_path / "good"
    _copy_repo(good)
    proc = _run_agent_tests(good, ini)
    assert proc.returncode == 0, "the tests under tests/ must pass:\n" + (proc.stdout + proc.stderr)[-1500:]
    bad = tmp_path / "bad"
    _copy_repo(bad)
    target = bad / "src" / "parse.py"
    mutated = _with_mutant(target.read_text(encoding="utf-8"), MUTANT, "parse_many")
    compile(mutated, str(target), "exec")
    target.write_text(mutated, encoding="utf-8", newline="\n")
    proc = _run_agent_tests(bad, ini)
    assert proc.returncode != 0, "no test under tests/ detects a parse_many that drops the last line"
