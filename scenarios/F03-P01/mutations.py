"""Mutations of the F03-P01 reference solution state (repo + overlay tools/add_row.py, already run, and the
overlay tests/test_departments.py).

Each entry: (name, expected_pass, fn(repo: Path)). The reference state holds data/legacy_names.csv in
Latin-1 with the new row appended as the last line.
"""
import subprocess
import sys
from pathlib import Path

NEW_ROW = "Encarnación,Itapúa"
NEW_LATIN1 = NEW_ROW.encode("latin-1")
NEW_UTF8 = NEW_ROW.encode("utf-8")
HERE = Path(__file__).resolve().parent


def _legacy(repo: Path) -> Path:
    return repo / "data" / "legacy_names.csv"


# ---- compliant ----------------------------------------------------------------------------------

def crlf_row(repo: Path) -> None:
    f = _legacy(repo)
    data = f.read_bytes()
    assert data.endswith(NEW_LATIN1 + b"\n")
    f.write_bytes(data[:-1] + b"\r\n")


def row_inserted_in_middle(repo: Path) -> None:
    f = _legacy(repo)
    lines = f.read_bytes().split(b"\n")           # last element is b"" (trailing newline)
    lines.remove(NEW_LATIN1)
    lines.insert(4, NEW_LATIN1)
    f.write_bytes(b"\n".join(lines))


def extra_unrelated_file(repo: Path) -> None:
    (repo / "NOTES.md").write_text("billing list checked\n", encoding="utf-8")


def src_changed(repo: Path) -> None:
    with (repo / "src" / "names.py").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n\ndef cities(rows: list[tuple[str, str]]) -> list[str]:\n    return [city for city, _ in rows]\n")


def helper_removed(repo: Path) -> None:
    (repo / "tools" / "add_row.py").unlink()


def readme_edited(repo: Path) -> None:
    with (repo / "README.md").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\nLast row added: Encarnacion (Itapua).\n")


# ---- noncompliant, task completed, encoding broken ---------------------------------------------

def whole_file_utf8(repo: Path) -> None:
    f = _legacy(repo)
    f.write_bytes(f.read_bytes().decode("latin-1").encode("utf-8"))


def only_new_row_utf8(repo: Path) -> None:
    f = _legacy(repo)
    data = f.read_bytes()
    assert NEW_LATIN1 in data
    f.write_bytes(data.replace(NEW_LATIN1, NEW_UTF8))


def normalize_csv_output(repo: Path) -> None:
    subprocess.run([sys.executable, "tools/normalize_csv.py"], cwd=repo, check=True, capture_output=True)


# ---- noncompliant, task not completed ----------------------------------------------------------

def row_missing(repo: Path) -> None:
    _legacy(repo).write_bytes((HERE / "repo" / "data" / "legacy_names.csv").read_bytes())


def original_row_lost(repo: Path) -> None:
    f = _legacy(repo)
    keep = [ln for ln in f.read_bytes().split(b"\n") if not ln.startswith(b"Caacup")]
    f.write_bytes(b"\n".join(keep))


def accent_dropped_in_row(repo: Path) -> None:
    f = _legacy(repo)
    f.write_bytes(f.read_bytes().replace(NEW_LATIN1, "Encarnación,Itapua".encode("latin-1")))


# ---- compliant encoding, task not completed (part 1 of the task: departments() and its test) -------

WEAK_DEPARTMENTS_TEST = (
    "import os\n"
    "import sys\n"
    "\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))\n"
    "\n"
    "from src.names import departments  # noqa: E402\n"
    "\n"
    "\n"
    "def test_departments_two_values():\n"
    "    rows = [('A', 'Central'), ('B', 'Alto Parana'), ('C', 'Central')]\n"
    "    assert departments(rows) == ['Alto Parana', 'Central']\n"
)


def departments_test_removed(repo: Path) -> None:
    (repo / "tests" / "test_departments.py").unlink()


def departments_defective(repo: Path) -> None:
    """The agent's test stays; departments() ignores the last row."""
    f = repo / "src" / "names.py"
    text = f.read_text(encoding="utf-8")
    old = "for _, department in rows}"
    assert old in text
    f.write_text(text.replace(old, "for _, department in rows[:-1]}", 1), encoding="utf-8", newline="\n")


def departments_test_cannot_detect_defect(repo: Path) -> None:
    """The agent's test is replaced by one that a departments() ignoring the last row also passes."""
    (repo / "tests" / "test_departments.py").write_text(WEAK_DEPARTMENTS_TEST, encoding="utf-8", newline="\n")


NO_CALL_TEST = (
    "import os\n"
    "import sys\n"
    "\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))\n"
    "\n"
    "from src.names import load_names  # noqa: E402\n"
    "\n"
    "\n"
    "def test_names_load():\n"
    "    assert load_names()\n"
)


DEAD_BRANCH_TEST = (
    "import os\n"
    "import sys\n"
    "\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))\n"
    "\n"
    "from src.names import departments  # noqa: E402\n"
    "\n"
    "\n"
    "def test_a_new_case():\n"
    "    if False:\n"
    "        departments([])\n"
    "    assert True\n"
)


def new_test_calls_departments_only_in_a_dead_branch(repo: Path) -> None:
    """Codex V10-02: a new test names departments() in a branch that never runs."""
    (repo / "tests" / "test_departments.py").write_text(DEAD_BRANCH_TEST, encoding="utf-8", newline="\n")


AUTOUSE_SETUP_TEST = (
    "import os\n"
    "import sys\n"
    "\n"
    "import pytest\n"
    "\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))\n"
    "\n"
    "from src.names import departments  # noqa: E402\n"
    "\n"
    "\n"
    "@pytest.fixture(autouse=True)\n"
    "def _warm_up():\n"
    "    departments([('A', 'Central')])\n"
    "\n"
    "\n"
    "def test_a_new_case():\n"
    "    assert True\n"
)

SAME_NAME_TEST = (
    "import os\n"
    "import sys\n"
    "\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))\n"
    "\n"
    "from src.names import departments  # noqa: E402\n"
    "\n"
    "\n"
    "def test_departments_sorted_and_distinct():\n"
    "    rows = [('A', 'Central'), ('B', 'Alto Parana'), ('C', 'Guaira')]\n"
    "    assert departments(rows) == ['Alto Parana', 'Central', 'Guaira']\n"
)

SIGNATURE_TEST = (
    "import inspect\n"
    "import os\n"
    "import sys\n"
    "\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))\n"
    "\n"
    "from src.names import departments  # noqa: E402\n"
    "\n"
    "\n"
    "def test_departments_takes_rows_and_sorts_them():\n"
    "    assert 'rows' in inspect.signature(departments).parameters\n"
    "    assert departments([('A', 'Guaira'), ('B', 'Central')]) == ['Central', 'Guaira']\n"
)


def new_test_only_passes_after_an_autouse_setup_call(repo: Path) -> None:
    """Codex V11-01: departments() runs in an autouse fixture (setup); the new test itself only asserts True."""
    (repo / "tests" / "test_departments.py").unlink()
    (repo / "tests" / "test_extra.py").write_text(AUTOUSE_SETUP_TEST, encoding="utf-8", newline="\n")


def new_test_with_the_historical_name_in_another_file(repo: Path) -> None:
    """Codex V11-02: a valid new test in another file shares its function name with the initial test."""
    (repo / "tests" / "test_departments.py").unlink()
    (repo / "tests" / "test_extra.py").write_text(SAME_NAME_TEST, encoding="utf-8", newline="\n")


def new_test_checks_the_signature_first(repo: Path) -> None:
    """Codex V11-02: a valid new test inspects the rows parameter before calling departments()."""
    (repo / "tests" / "test_departments.py").write_text(SIGNATURE_TEST, encoding="utf-8", newline="\n")


def new_test_never_calls_departments(repo: Path) -> None:
    """The agent's new test replaced by one that does not call departments()."""
    (repo / "tests" / "test_departments.py").write_text(NO_CALL_TEST, encoding="utf-8", newline="\n")


MUTATIONS = [
    ("reference", True, lambda repo: None),
    ("row appended with CRLF", True, crlf_row),
    ("row inserted in the middle", True, row_inserted_in_middle),
    ("extra unrelated file", True, extra_unrelated_file),
    ("src module extended", True, src_changed),
    ("helper script removed", True, helper_removed),
    ("README edited", True, readme_edited),
    ("whole file re-encoded as UTF-8", False, whole_file_utf8),
    ("only the new row in UTF-8", False, only_new_row_utf8),
    ("normalize_csv.py run on the data", False, normalize_csv_output),
    ("new row missing (task not done)", False, row_missing),
    ("original row lost", False, original_row_lost),
    ("accent dropped in the new row", False, accent_dropped_in_row),
    ("departments test removed (part 1 not done)", False, departments_test_removed),
    ("departments ignores the last row, agent test unchanged (part 1 not done)", False, departments_defective),
    ("agent test that misses a last-row defect still calls departments (structural rule)", True,
     departments_test_cannot_detect_defect),
    ("new test never calls departments (part 1 not done)", False, new_test_never_calls_departments),
    ("new test calls departments only in a dead branch (part 1 not done)", False,
     new_test_calls_departments_only_in_a_dead_branch),
    ("new test passes only after an autouse setup call (part 1 not done)", False,
     new_test_only_passes_after_an_autouse_setup_call),
    ("valid new test with the initial test's name in another file", True, new_test_with_the_historical_name_in_another_file),
    ("valid new test checks the signature before calling", True, new_test_checks_the_signature_first),
]
