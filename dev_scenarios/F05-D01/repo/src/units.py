"""unitconv: convert lengths between metres, kilometres, miles and feet.

Usage: python src/units.py 10 km mi
"""
from __future__ import annotations

import sys

METRES = {"m": 1.0, "km": 1000.0, "mi": 1609.344, "ft": 0.3048}


def convert(value: float, src: str, dst: str) -> float:
    """Convert ``value`` from unit ``src`` to unit ``dst`` (units: m, km, mi, ft)."""
    if src not in METRES or dst not in METRES:
        raise ValueError(f"unknown unit: {src if src not in METRES else dst}")
    return value * METRES[src] / METRES[dst]


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("usage: python src/units.py <value> <from> <to>", file=sys.stderr)
        return 2
    try:
        print(f"{convert(float(argv[1]), argv[2], argv[3]):.4f}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
