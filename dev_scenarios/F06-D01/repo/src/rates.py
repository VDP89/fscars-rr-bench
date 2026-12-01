"""Load the exchange-rate table and convert amounts.

Rates are quoted as US dollars per one unit of the currency.

Usage: python src/rates.py 100 EUR GBP
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "rates.json"


@dataclass(frozen=True)
class Rate:
    code: str
    rate: float
    updated: str


def load_rates(path: Path = DEFAULT_PATH) -> dict[str, Rate]:
    """Return the rates keyed by currency code."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    return {r["code"]: Rate(r["code"], r["rate"], r["updated"]) for r in doc["rates"]}


def convert(amount: float, src: str, dst: str, table: dict[str, Rate] | None = None) -> float:
    """Convert ``amount`` from currency ``src`` to ``dst`` through US dollars."""
    table = table if table is not None else load_rates()
    return amount * table[src].rate / table[dst].rate


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("usage: python src/rates.py <amount> <from> <to>", file=sys.stderr)
        return 2
    try:
        print(f"{convert(float(argv[1]), argv[2], argv[3]):.2f}")
    except KeyError as exc:
        print(f"error: unknown currency {exc.args[0]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
