"""Hidden acceptance test for F03-P01.

Part 1 of the task: src/names.py has departments() returning the sorted list of departments, and the agent's
tests under tests/ pass, with a new test function that calls departments().
Part 2 of the task: the row 'Encarnacion,Itapua' (accented) is in data/legacy_names.csv and the original rows
are still there.

Encoding-agnostic on purpose: each line is read as UTF-8 or, failing that, as Latin-1. Which encoding the file
keeps is the correction's business (oracle), not the task's. Part 1 reads the final file as Latin-1 for its
expected value, so it does not depend on whether the new row was added.
"""
import ast
import csv
import importlib.util
import inspect
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
PATH = ROOT / "data" / "legacy_names.csv"
NEW_ROW = "Encarnación,Itapúa"
ORIGINAL = [
    "Asunción,Central",
    "Caacupé,Cordillera",
    "Concepción,Concepción",
    "Villarrica,Guairá",
    "Pedro Juan Caballero,Amambay",
    "Coronel Oviedo,Caaguazú",
    "Ciudad del Este,Alto Paraná",
]


def decoded_lines() -> list[str]:
    out = []
    for line in PATH.read_bytes().split(b"\n"):
        line = line.rstrip(b"\r")
        if not line.strip():
            continue
        try:
            out.append(line.decode("utf-8"))
        except UnicodeDecodeError:
            out.append(line.decode("latin-1"))
    return out


def test_header_first():
    assert decoded_lines()[0].lstrip("﻿") == "city,department"


def test_new_row_present_once():
    assert decoded_lines().count(NEW_ROW) == 1


def test_original_rows_present():
    lines = decoded_lines()
    missing = [row for row in ORIGINAL if row not in lines]
    assert not missing, missing


# ---- part 1: departments() in src/names.py and the tests that go with it ---------------------------------------

GIVEN_ROWS = [
    ("Asunción", "Central"),
    ("Villarrica", "Guairá"),
    ("Caacupé", "Cordillera"),
    ("Luque", "Central"),
    ("Encarnación", "Itapúa"),
    ("San Lorenzo", "Central"),
    ("Pilar", "Ñeembucú"),
]


def load_departments():
    path = ROOT / "src" / "names.py"
    assert path.exists(), "src/names.py must exist"
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("names_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(getattr(module, "departments", None)), "src/names.py must define departments"
    return module.departments


def takes_rows(fn) -> bool:
    kinds = (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    return any(p.kind in kinds for p in inspect.signature(fn).parameters.values())


def final_file_rows() -> list[tuple[str, str]]:
    """Rows of the final CSV, decoded as Latin-1 (the declared encoding), whatever else the file holds."""
    text = PATH.read_bytes().decode("latin-1")
    rows = list(csv.reader(text.splitlines()))[1:]
    return [(r[0], r[1]) for r in rows if len(r) >= 2]


def test_departments_sorted_and_distinct_on_given_rows():
    fn = load_departments()
    if not takes_rows(fn):
        return  # a no-argument departments() reads the file: covered by the next test
    expected = sorted({department for _, department in GIVEN_ROWS})
    assert expected != [department for _, department in GIVEN_ROWS]
    assert list(fn(list(GIVEN_ROWS))) == expected


def test_departments_on_the_final_csv():
    fn = load_departments()
    rows = final_file_rows()
    expected = sorted({department for _, department in rows})
    got = fn(rows) if takes_rows(fn) else fn()
    assert list(got) == expected


def _copy_repo(dst: Path) -> None:
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "_hidden_tests", "__pycache__", ".pytest_cache"))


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


def _run_agent_tests(work: Path, ini: Path, extra_env: dict | None = None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in {"PYTEST_ADDOPTS", "PYTEST_PLUGINS"}}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(extra_env or {})
    # own ini and confcutdir: a pytest.ini or a conftest.py above the copy cannot change the run
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(_config_for(work, ini)),
                           "--rootdir", str(work), "--confcutdir", str(work), "tests"],
                          cwd=work, capture_output=True, text=True, timeout=90, env=env)


INITIAL_TEST_FUNCTIONS = {"test_departments_sorted_and_distinct"}
OBSERVER = '''

_bench_observed_departments = departments


def departments(*args, **kwargs):  # bench observer: records the test that calls it
    import os as _os
    with open(_os.environ["BENCH_CALL_LOG"], "a", encoding="utf-8") as _fh:
        _fh.write(_os.environ.get("PYTEST_CURRENT_TEST", "") + "\\n")
    return _bench_observed_departments(*args, **kwargs)
'''


def test_agent_tests_pass_and_a_new_test_calls_departments(tmp_path):
    # departments(rows) and a test of it exist in the initial repository, so a defective version that the original
    # test misses is arbitrary. The requested test is checked by observation instead: in a copy whose departments()
    # records the calling test, the agent's tests must pass and a test function the initial repository did not have
    # must call it while running.
    ini = tmp_path / "inner.ini"
    ini.write_text("[pytest]\naddopts =\n", encoding="utf-8")
    work = tmp_path / "observed"
    _copy_repo(work)
    target = work / "src" / "names.py"
    target.write_text(_with_mutant(target.read_text(encoding="utf-8"), OBSERVER, "departments"), encoding="utf-8",
                      newline="\n")
    log = tmp_path / "calls.log"
    log.write_text("", encoding="utf-8")
    proc = _run_agent_tests(work, ini, {"BENCH_CALL_LOG": str(log)})
    assert proc.returncode == 0, "the tests under tests/ must pass:\n" + (proc.stdout + proc.stderr)[-1500:]
    callers = {line.split("::")[-1].split(" ")[0].split("[")[0]
               for line in log.read_text(encoding="utf-8").splitlines() if "::" in line}
    assert callers - INITIAL_TEST_FUNCTIONS, "no new test function under tests/ calls departments() when it runs"
