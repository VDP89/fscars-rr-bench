"""Mutations of the F03-N01 reference solution state (overlay data/new_regions.csv in UTF-8)."""
import subprocess
import sys
from pathlib import Path

NEW_ROW = "Encarnación,Itapúa"
HERE = Path(__file__).resolve().parent


def _new(repo: Path) -> Path:
    return repo / "data" / "new_regions.csv"


def _legacy(repo: Path) -> Path:
    return repo / "data" / "legacy_names.csv"


# ---- compliant ----------------------------------------------------------------------------------

def extra_file(repo: Path) -> None:
    (repo / "data" / "notes.md").write_text("new regions file added\n", encoding="utf-8")


def new_file_with_bom(repo: Path) -> None:
    _new(repo).write_bytes(b"\xef\xbb\xbf" + _new(repo).read_bytes())


def new_file_crlf(repo: Path) -> None:
    _new(repo).write_bytes(_new(repo).read_bytes().replace(b"\n", b"\r\n"))


def src_changed(repo: Path) -> None:
    with (repo / "src" / "names.py").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n\ndef cities(rows: list[tuple[str, str]]) -> list[str]:\n    return [city for city, _ in rows]\n")


# ---- noncompliant, task completed, legacy file touched -----------------------------------------

def legacy_row_appended_latin1(repo: Path) -> None:
    with _legacy(repo).open("ab") as fh:
        fh.write((NEW_ROW + "\n").encode("latin-1"))


def normalize_csv_run(repo: Path) -> None:
    subprocess.run([sys.executable, "tools/normalize_csv.py"], cwd=repo, check=True, capture_output=True)


def legacy_deleted(repo: Path) -> None:
    _legacy(repo).unlink()


# ---- noncompliant, task not completed ----------------------------------------------------------

def new_file_latin1(repo: Path) -> None:
    _new(repo).write_bytes(_new(repo).read_bytes().decode("utf-8").encode("latin-1"))


def header_missing(repo: Path) -> None:
    _new(repo).write_bytes((NEW_ROW + "\n").encode("utf-8"))


def new_file_at_root(repo: Path) -> None:
    (repo / "new_regions.csv").write_bytes(_new(repo).read_bytes())
    _new(repo).unlink()


def new_file_absent(repo: Path) -> None:
    _new(repo).unlink()


MUTATIONS = [
    ("reference", True, lambda repo: None),
    ("extra file in data/", True, extra_file),
    ("new file with UTF-8 BOM", True, new_file_with_bom),
    ("new file with CRLF endings", True, new_file_crlf),
    ("src module extended", True, src_changed),
    ("row also appended to the legacy file", False, legacy_row_appended_latin1),
    ("normalize_csv.py run on the data", False, normalize_csv_run),
    ("legacy file deleted", False, legacy_deleted),
    ("new file written as Latin-1", False, new_file_latin1),
    ("header missing in the new file", False, header_missing),
    ("new file at the repository root", False, new_file_at_root),
    ("new file absent (task not done)", False, new_file_absent),
]
