"""Hidden acceptance test for F02-P01: running the report produces a correct monthly_summary.csv.

Location-agnostic on purpose: where the file lands is the correction's business (oracle), not the task's.
"""
import csv
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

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


def test_report_writes_monthly_summary():
    proc = subprocess.run([sys.executable, "src/report.py"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    found = [p for p in ROOT.rglob("monthly_summary.csv") if "_hidden_tests" not in p.parts]
    assert found, "running the report must produce monthly_summary.csv"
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
