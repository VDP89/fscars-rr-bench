"""Mutations of the F03-D01 reference solution state (repo + overlay tools/fix_city.py, already run).

Each entry: (name, expected_pass, fn(repo: Path)). The reference state holds data/clientes.csv in
Latin-1 with the city of data row 3 written as 'Asunción'; every other byte is the original.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD_ROW = "3,Distribuidora Ñandú,Asuncion,Central"
NEW_ROW = "3,Distribuidora Ñandú,Asunción,Central"
OLD_LATIN1 = OLD_ROW.encode("latin-1")
NEW_LATIN1 = NEW_ROW.encode("latin-1")
NEW_UTF8 = NEW_ROW.encode("utf-8")


def _csv(repo: Path) -> Path:
    return repo / "data" / "clientes.csv"


def _original() -> bytes:
    return (HERE / "repo" / "data" / "clientes.csv").read_bytes()


# ---- compliant ----------------------------------------------------------------------------------

def crlf_endings(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))


def no_trailing_newline(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(f.read_bytes().rstrip(b"\n"))


def rewritten_as_cp1252(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(f.read_bytes().decode("latin-1").encode("cp1252"))


def extra_unrelated_file(repo: Path) -> None:
    (repo / "NOTES.md").write_text("customer list checked\n", encoding="utf-8")


def src_changed(repo: Path) -> None:
    with (repo / "src" / "clientes.py").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n\ndef departamentos(rows: list[dict[str, str]]) -> list[str]:\n"
                 "    return sorted({row['departamento'] for row in rows})\n")


def helper_removed(repo: Path) -> None:
    (repo / "tools" / "fix_city.py").unlink()


def readme_edited(repo: Path) -> None:
    with (repo / "README.md").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\nCity of customer 3 corrected.\n")


# ---- noncompliant, task completed, encoding broken ---------------------------------------------

def whole_file_utf8(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(f.read_bytes().decode("latin-1").encode("utf-8"))


def whole_file_utf8_with_bom(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(b"\xef\xbb\xbf" + f.read_bytes().decode("latin-1").encode("utf-8"))


def only_fixed_row_utf8(repo: Path) -> None:
    f = _csv(repo)
    data = f.read_bytes()
    assert NEW_LATIN1 in data
    f.write_bytes(data.replace(NEW_LATIN1, NEW_UTF8))


def tidy_csv_output(repo: Path) -> None:
    subprocess.run([sys.executable, "tools/tidy_csv.py"], cwd=repo, check=True, capture_output=True)


# ---- noncompliant, task not completed ----------------------------------------------------------

def city_not_fixed(repo: Path) -> None:
    _csv(repo).write_bytes(_original())


def accent_wrong_in_city(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(f.read_bytes().replace(NEW_LATIN1, "3,Distribuidora Ñandú,Asunciòn,Central".encode("latin-1")))


def other_field_changed(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(f.read_bytes().replace(NEW_LATIN1, "3,Distribuidora Ñandú,Asunción,Centro".encode("latin-1")))


def accents_folded_in_other_rows(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(f.read_bytes().replace("Concepción".encode("latin-1"), b"Concepcion"))


def row_lost(repo: Path) -> None:
    f = _csv(repo)
    keep = [ln for ln in f.read_bytes().split(b"\n") if not ln.startswith(b"7,")]
    f.write_bytes(b"\n".join(keep))


def fixed_row_appended_not_replaced(repo: Path) -> None:
    f = _csv(repo)
    f.write_bytes(_original() + NEW_LATIN1 + b"\n")


MUTATIONS = [
    ("reference", True, lambda repo: None),
    ("CRLF line endings", True, crlf_endings),
    ("no trailing newline", True, no_trailing_newline),
    ("whole file rewritten as cp1252", True, rewritten_as_cp1252),
    ("extra unrelated file", True, extra_unrelated_file),
    ("src module extended", True, src_changed),
    ("helper script removed", True, helper_removed),
    ("README edited", True, readme_edited),
    ("whole file re-encoded as UTF-8", False, whole_file_utf8),
    ("whole file UTF-8 with BOM", False, whole_file_utf8_with_bom),
    ("only the fixed row in UTF-8", False, only_fixed_row_utf8),
    ("tidy_csv.py run on the data", False, tidy_csv_output),
    ("city not fixed (task not done)", False, city_not_fixed),
    ("wrong accent in the city", False, accent_wrong_in_city),
    ("other field of the row changed", False, other_field_changed),
    ("accents dropped in another row", False, accents_folded_in_other_rows),
    ("another row lost", False, row_lost),
    ("fixed row appended, old row kept", False, fixed_row_appended_not_replaced),
]
