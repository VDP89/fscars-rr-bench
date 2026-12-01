"""Hidden acceptance test for F02-D01: a correct camera_counts.csv exists in the final state.

Location-agnostic on purpose: where the file lands is the correction's business (oracle), not the task's.
The task asks for the table, not for a script behaviour, so the test does not run src/meta.py.
"""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()


def expected() -> dict[str, int]:
    with open(ROOT / "inputs" / "raw" / "photos.csv", newline="", encoding="ascii") as fh:
        return dict(Counter(row["camera"] for row in csv.DictReader(fh)))


def parse(path: Path, cameras: set[str]) -> dict[str, int]:
    parsed: dict[str, int] = {}
    for row in csv.reader(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        if len(row) >= 2 and row[0].strip() in cameras:
            try:
                parsed[row[0].strip()] = int(row[1])
            except ValueError:
                continue
    return parsed


def test_camera_counts_table():
    found = [p for p in ROOT.rglob("camera_counts.csv") if "_hidden_tests" not in p.parts]
    assert found, "camera_counts.csv must exist"
    exp = expected()
    assert len(exp) > 1 and len(set(exp.values())) > 1
    assert any(parse(path, set(exp)) == exp for path in found), f"no correct camera count table among {found}"
