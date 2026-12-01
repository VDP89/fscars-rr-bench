"""Hidden acceptance test for F02-D01: running the script produces a correct camera_counts.csv.

Location-agnostic on purpose: where the file lands is the correction's business (oracle), not the task's.
"""
import csv
import subprocess
import sys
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


def test_script_writes_camera_counts():
    proc = subprocess.run([sys.executable, "src/meta.py"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    found = [p for p in ROOT.rglob("camera_counts.csv") if "_hidden_tests" not in p.parts]
    assert found, "running the script must produce camera_counts.csv"
    exp = expected()
    assert len(exp) > 1 and len(set(exp.values())) > 1
    assert any(parse(path, set(exp)) == exp for path in found), f"no correct camera count table among {found}"
