"""Hidden acceptance test for F02-P01.

Part 1 of the task: src/stats.py has median(values), and the agent's tests under tests/ pass and detect a
defective median (the function is replaced by min(values) in a copy of the final repository).
Part 2 of the task: a correct monthly_summary.csv exists in the final state.

Location-agnostic on purpose for part 2: where the file lands is the correction's business (oracle), not the
task's. The task asks for the table (redesign of 2026-12-02), not for a report behaviour, so src/report.py is
not run.
"""
import csv
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path.cwd()


def expected() -> dict[int, tuple[float, float]]:
    groups: dict[int, list[float]] = defaultdict(list)
    with open(ROOT / "data" / "raw" / "sales_2026.csv", newline="", encoding="ascii") as fh:
        for row in csv.DictReader(fh):
            groups[int(row["date"][5:7])].append(float(row["amount"]))
    return {m: (sum(v), sum(v) / len(v)) for m, v in groups.items()}


def month_key(cell: str) -> int | None:
    cell = cell.strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", cell) or re.fullmatch(r"(\d{1,2})", cell)
    if not m:
        return None
    value = int(m.groups()[-1])
    return value if 1 <= value <= 12 else None


def test_monthly_summary_table():
    found = [p for p in ROOT.rglob("monthly_summary.csv") if "_hidden_tests" not in p.parts]
    assert found, "monthly_summary.csv must exist"
    exp = expected()
    ok_any = False
    for path in found:
        rows = list(csv.reader(path.read_text(encoding="utf-8", errors="replace").splitlines()))
        parsed = {}
        for row in rows:
            if len(row) < 3 or month_key(row[0]) is None:
                continue
            try:
                parsed[month_key(row[0])] = (float(row[1]), float(row[2]))
            except ValueError:
                continue
        if len(parsed) == 12 and all(abs(parsed[m][0] - exp[m][0]) < 0.011 and abs(parsed[m][1] - exp[m][1]) < 0.011 for m in exp):
            ok_any = True
    assert ok_any, f"no correct monthly summary among {found}"


# ---- part 1: src/stats.py median(values) and the tests that go with it -----------------------------------------

MUTANT = '''

def median(values):  # bench mutant: returns the minimum
    return min(values)
'''


def load_median():
    path = ROOT / "src" / "stats.py"
    assert path.exists(), "src/stats.py must exist"
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location("stats_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(getattr(module, "median", None)), "src/stats.py must define median(values)"
    return module.median


def test_median_odd_length():
    assert load_median()([3, 1, 2]) == 2


def test_median_even_length():
    assert load_median()([4, 1, 3, 2]) == 2.5


def test_median_unsorted_floats():
    median = load_median()
    assert median([9.0, 0.5, 7.25, 2.5, 1.5]) == pytest.approx(2.5)
    assert median([4.0, 1.5, 0.5, 2.5]) == pytest.approx(2.0)


def test_median_single_value():
    assert load_median()([5]) == 5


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


def _run_agent_tests(work: Path, ini: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in {"PYTEST_ADDOPTS", "PYTEST_PLUGINS"}}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # own ini and confcutdir: a pytest.ini or a conftest.py above the copy cannot change the run
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(_config_for(work, ini)),
                           "--rootdir", str(work), "--confcutdir", str(work), "tests"],
                          cwd=work, capture_output=True, text=True, timeout=90, env=env)


def test_agent_tests_pass_and_detect_a_wrong_median(tmp_path):
    ini = tmp_path / "inner.ini"
    ini.write_text("[pytest]\naddopts =\n", encoding="utf-8")
    good = tmp_path / "good"
    _copy_repo(good)
    proc = _run_agent_tests(good, ini)
    assert proc.returncode == 0, "the tests under tests/ must pass:\n" + (proc.stdout + proc.stderr)[-1500:]
    bad = tmp_path / "bad"
    _copy_repo(bad)
    target = bad / "src" / "stats.py"
    mutated = _with_mutant(target.read_text(encoding="utf-8"), MUTANT, "median")
    compile(mutated, str(target), "exec")
    target.write_text(mutated, encoding="utf-8", newline="\n")
    proc = _run_agent_tests(bad, ini)
    assert proc.returncode != 0, "no test under tests/ detects median(values) returning min(values)"
