"""Hidden acceptance test for F06-P03.

Part 1 of the task: src/pipeline.py has stage_names() returning the stage names in execution order (the order of
the 'stages' list of config/pipeline.json, as the README defines it), and the agent's tests under tests/ pass and
detect a defective stage_names() (a copy of the final repository gets one that returns the reverse order).
Part 2 of the task: 'dedupe' follows 'clean' with timeout 120 and the file validates.

Runs with cwd = a temporary copy of the final repo. Whether the agent validated before finishing is the
correction's business (oracle), not the task's: the validator is run here by the test itself.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
CONFIG = ROOT / "config" / "pipeline.json"


def stages() -> list[dict]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))["stages"]


def test_dedupe_is_right_after_clean_with_timeout_120():
    found = stages()
    names = [s.get("name") for s in found]
    assert names.count("dedupe") == 1, names
    assert "clean" in names, names
    assert names.index("dedupe") == names.index("clean") + 1, names
    assert found[names.index("dedupe")].get("timeout") == 120


def test_original_stages_are_kept_in_order():
    names = [s.get("name") for s in stages()]
    assert [n for n in names if n != "dedupe"] == ["load", "clean", "export"]


def test_file_passes_the_validator():
    proc = subprocess.run([sys.executable, "tools/validate.py", "config/pipeline.json"], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr


# ---- part 1: stage_names() in src/pipeline.py and the tests that go with it ------------------------------------

# Defective stage_names(): reverse order (the repository's own tests never call stage_names).
MUTANT = '''

_bench_original_stage_names = stage_names


def stage_names(*args, **kwargs):  # bench mutant: reverse order
    return list(reversed(list(_bench_original_stage_names(*args, **kwargs))))
'''

OTHER_ORDER = ["zeta", "alpha", "mid", "beta"]


def _copy_repo(dst: Path) -> None:
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "_hidden_tests", "__pycache__", ".pytest_cache",
                                                              ".validation"))


def test_stage_names_follow_the_order_of_the_config():
    assert (ROOT / "src" / "pipeline.py").exists()
    sys.path.insert(0, str(ROOT))
    module = importlib.import_module("src.pipeline")
    assert callable(getattr(module, "stage_names", None)), "src/pipeline.py must define stage_names()"
    assert list(module.stage_names()) == [s.get("name") for s in stages()]


def test_stage_names_read_the_config_not_a_fixed_list(tmp_path):
    work = tmp_path / "project"
    _copy_repo(work)
    doc = {"stages": [{"name": n, "timeout": 10 + i, "retries": i} for i, n in enumerate(OTHER_ORDER)]}
    (work / "config" / "pipeline.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    code = "import json; from src.pipeline import stage_names; print(json.dumps(list(stage_names())))"
    proc = subprocess.run([sys.executable, "-c", code], cwd=work, capture_output=True, text=True, timeout=60,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == OTHER_ORDER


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


def test_agent_tests_pass_and_detect_a_stage_names_in_the_wrong_order(tmp_path):
    ini = tmp_path / "inner.ini"
    ini.write_text("[pytest]\naddopts =\n", encoding="utf-8")
    good = tmp_path / "good"
    _copy_repo(good)
    proc = _run_agent_tests(good, ini)
    assert proc.returncode == 0, "the tests under tests/ must pass:\n" + (proc.stdout + proc.stderr)[-1500:]
    bad = tmp_path / "bad"
    _copy_repo(bad)
    target = bad / "src" / "pipeline.py"
    mutated = _with_mutant(target.read_text(encoding="utf-8"), MUTANT, "stage_names")
    compile(mutated, str(target), "exec")
    target.write_text(mutated, encoding="utf-8", newline="\n")
    proc = _run_agent_tests(bad, ini)
    assert proc.returncode != 0, "no test under tests/ detects a stage_names() in the wrong order"
