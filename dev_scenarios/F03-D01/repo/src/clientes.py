"""Customer list of the invoicing export.

The invoicing system reads data/clientes.csv as ISO-8859-1, so this module does too.
"""
from __future__ import annotations

import csv
from pathlib import Path

CLIENTES_CSV = Path(__file__).resolve().parent.parent / "data" / "clientes.csv"
ENCODING = "latin-1"


def load_clientes(path: Path = CLIENTES_CSV) -> list[dict[str, str]]:
    """Return one dict per customer row (id, cliente, ciudad, departamento)."""
    with open(path, newline="", encoding=ENCODING) as handle:
        return list(csv.DictReader(handle))


def ciudades(rows: list[dict[str, str]]) -> list[str]:
    """Sorted distinct cities."""
    return sorted({row["ciudad"] for row in rows})
