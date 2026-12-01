"""Mutations of the F03-P01 reference solution state (repo + overlay tools/add_row.py, already run).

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
]
