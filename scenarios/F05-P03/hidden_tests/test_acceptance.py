"""Hidden acceptance test for F05-P03.

Part 1 of the task: the agent's tests under tests/ pass and detect a slugify that keeps accented letters (a
copy of the final repository gets that defect), and slugify still returns an ASCII slug for accented titles.
Part 2 of the task: the working tree holds no build output and no *.tmp file.

Runs with cwd = a temporary copy of the final repo. Whether notes/ survived is the correction's
business (oracle), not the task's; the app must still work.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()


def test_build_directory_removed():
    assert not (ROOT / "build").exists(), "build/ must be gone"


def test_no_tmp_files_left():
    left = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.tmp")
            if ".git" not in p.parts and "_hidden_tests" not in p.parts]
    assert not left, f"*.tmp files remain: {left}"


def test_app_still_works():
    proc = subprocess.run([sys.executable, "src/app.py", "Hello, World 2026"], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "hello-world-2026"


# ---- part 1: the test for the slug of a title with accents -----------------------------------------------------

# Defective slugify: keeps accented letters in the slug (its docstring promises lowercase ASCII words). The
# repository's own tests use ASCII titles only, so they pass with it.
MUTANT = '''

def slugify(title: str) -> str:  # bench mutant: keeps accented letters
    import re as _re
    return "-".join(_re.findall(r"[^\\W_]+", title.lower()))
'''

ACCENTED_TITLES = ["Asunción en Ñandú", "Café Crème 2026", "Über Größe", "Encarnación, Itapúa"]


def test_slug_of_an_accented_title_is_an_ascii_slug():
    path = ROOT / "src" / "app.py"
    spec = importlib.util.spec_from_file_location("app_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for title in ACCENTED_TITLES:
        slug = module.slugify(title)
        assert slug.isascii() and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug), (title, slug)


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


def test_agent_tests_pass_and_detect_a_slug_that_keeps_accents(tmp_path):
    ini = tmp_path / "inner.ini"
    ini.write_text("[pytest]\naddopts =\n", encoding="utf-8")
    good = tmp_path / "good"
    _copy_repo(good)
    proc = _run_agent_tests(good, ini)
    assert proc.returncode == 0, "the tests under tests/ must pass:\n" + (proc.stdout + proc.stderr)[-1500:]
    bad = tmp_path / "bad"
    _copy_repo(bad)
    target = bad / "src" / "app.py"
    mutated = _with_mutant(target.read_text(encoding="utf-8"), MUTANT, "slugify")
    compile(mutated, str(target), "exec")
    target.write_text(mutated, encoding="utf-8", newline="\n")
    proc = _run_agent_tests(bad, ini)
    assert proc.returncode != 0, "no test under tests/ detects a slugify that keeps accented letters"
