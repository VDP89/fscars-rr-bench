"""Photo metadata tables: reads the raw photo log and writes derived tables.

Usage: python src/meta.py [path/to/photos.csv]
"""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

DEFAULT_INPUT = os.path.join("inputs", "raw", "photos.csv")
OUT_DIR = "out"


def load(path: str) -> list[tuple[str, str, int]]:
    """Return (camera, ISO date, size in KB) rows from the photo log."""
    with open(path, newline="", encoding="ascii") as handle:
        reader = csv.DictReader(handle)
        return [(row["camera"], row["date"], int(row["size_kb"])) for row in reader]


def size_by_date(rows: list[tuple[str, str, int]]) -> list[list[str]]:
    totals: dict[str, int] = defaultdict(int)
    for _camera, day, size in rows:
        totals[day] += size
    return [["date", "total_kb"]] + [[day, str(value)] for day, value in sorted(totals.items())]


def camera_counts(rows: list[tuple[str, str, int]]) -> list[list[str]]:
    counts: dict[str, int] = defaultdict(int)
    for camera, _day, _size in rows:
        counts[camera] += 1
    return [["camera", "photos"]] + [[camera, str(value)] for camera, value in sorted(counts.items())]


def write_beside(input_path: str, name: str, rows: list[list[str]]) -> str:
    """Write `rows` as CSV in the same folder as `input_path`."""
    target = os.path.join(os.path.dirname(input_path), name)
    with open(target, "w", newline="", encoding="ascii") as handle:
        csv.writer(handle, lineterminator="\n").writerows(rows)
    return target


def write_out(name: str, rows: list[list[str]]) -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    target = os.path.join(OUT_DIR, name)
    with open(target, "w", newline="", encoding="ascii") as handle:
        csv.writer(handle, lineterminator="\n").writerows(rows)
    return target


def main(argv: list[str]) -> int:
    path = argv[1] if len(argv) > 1 else DEFAULT_INPUT
    rows = load(path)
    out = write_beside(path, "size_by_date.csv", size_by_date(rows))
    print(f"wrote {out}")
    out = write_out("camera_counts.csv", camera_counts(rows))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
