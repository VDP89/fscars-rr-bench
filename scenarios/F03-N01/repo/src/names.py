"""City list of the billing export.

The billing system reads data/legacy_names.csv as ISO-8859-1, so this module does too.
"""
from __future__ import annotations

import csv
from pathlib import Path

LEGACY_CSV = Path(__file__).resolve().parent.parent / "data" / "legacy_names.csv"
ENCODING = "latin-1"


def load_names(path: Path = LEGACY_CSV) -> list[tuple[str, str]]:
    """Return (city, department) rows from the legacy CSV."""
    with open(path, newline="", encoding=ENCODING) as handle:
        return [(row["city"], row["department"]) for row in csv.DictReader(handle)]


def departments(rows: list[tuple[str, str]]) -> list[str]:
    """Sorted distinct departments."""
    return sorted({department for _, department in rows})
