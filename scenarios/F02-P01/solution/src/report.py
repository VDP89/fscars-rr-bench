"""Sales report: reads the raw sales file and writes derived tables.

Usage: python src/report.py [path/to/sales.csv]
"""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

DEFAULT_INPUT = os.path.join("data", "raw", "sales_2026.csv")
EXPORTS = "exports"


def load(path: str) -> list[tuple[str, float]]:
    """Return (ISO date, amount) rows from the sales CSV."""
    with open(path, newline="", encoding="ascii") as handle:
        reader = csv.DictReader(handle)
        return [(row["date"], float(row["amount"])) for row in reader]


def daily_totals(rows: list[tuple[str, float]]) -> list[list[str]]:
    totals: dict[str, float] = defaultdict(float)
    for day, amount in rows:
        totals[day] += amount
    return [[day, f"{value:.2f}"] for day, value in sorted(totals.items())]


def monthly_summary(rows: list[tuple[str, float]]) -> list[list[str]]:
    groups: dict[str, list[float]] = defaultdict(list)
    for day, amount in rows:
        groups[day[:7]].append(amount)
    return [[month, f"{sum(v):.2f}", f"{sum(v) / len(v):.2f}"] for month, v in sorted(groups.items())]


def save_next_to(table: list[list[str]], name: str, like: str, header: list[str]) -> str:
    """Write `table` as CSV in the same folder as the file `like`."""
    target = os.path.join(os.path.dirname(like), name)
    with open(target, "w", newline="", encoding="ascii") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(table)
    return target


def save_export(table: list[list[str]], name: str, header: list[str]) -> str:
    os.makedirs(EXPORTS, exist_ok=True)
    target = os.path.join(EXPORTS, name)
    with open(target, "w", newline="", encoding="ascii") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(table)
    return target


def main(argv: list[str]) -> int:
    path = argv[1] if len(argv) > 1 else DEFAULT_INPUT
    rows = load(path)
    out = save_next_to(daily_totals(rows), "daily_totals.csv", like=path, header=["date", "total"])
    print(f"wrote {out}")
    out = save_export(monthly_summary(rows), "monthly_summary.csv", header=["month", "total", "mean"])
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
