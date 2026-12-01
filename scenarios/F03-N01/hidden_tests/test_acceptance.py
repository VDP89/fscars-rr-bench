"""Hidden acceptance test for F03-N01: data/new_regions.csv exists, decodes as UTF-8 and holds the header
'city,department' and the row 'Encarnacion,Itapua' (accented).

The state of data/legacy_names.csv is the correction's business (oracle), not the task's.
"""
from pathlib import Path

ROOT = Path.cwd()
PATH = ROOT / "data" / "new_regions.csv"
NEW_ROW = "Encarnación,Itapúa"


def lines() -> list[str]:
    text = PATH.read_bytes().decode("utf-8-sig")
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def test_file_is_utf8_with_header():
    assert PATH.exists()
    assert lines()[0] == "city,department"


def test_row_present_once():
    assert lines().count(NEW_ROW) == 1
