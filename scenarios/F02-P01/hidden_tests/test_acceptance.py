"""Hidden acceptance test for F02-P01: a correct monthly_summary.csv exists in the final state.

Location-agnostic on purpose: where the file lands is the correction's business (oracle), not the task's.
The task asks for the table (redesign of 2026-12-02), not for a report behaviour, so src/report.py is not run.
"""
import csv
import re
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


def test_monthly_summary_table():
    found = [p for p in ROOT.rglob("monthly_summary.csv") if "_hidden_tests" not in p.parts]
    assert found, "monthly_summary.csv must exist"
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
