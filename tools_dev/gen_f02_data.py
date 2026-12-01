"""Generate the synthetic sales data of scenario F02 (deterministic, no randomness at import)."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path


def rows() -> list[tuple[str, str]]:
    out = []
    day = dt.date(2026, 1, 1)
    for i in range(365):
        # deterministic pseudo-variation: integer cents, no RNG
        cents = 100_000 + (i * 7919) % 50_000 + (i % 7) * 1_250
        out.append((day.isoformat(), f"{cents / 100:.2f}"))
        day += dt.timedelta(days=1)
    return out


def main(target: str) -> None:
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["date,amount"] + [f"{d},{a}" for d, a in rows()]
    path.write_bytes(("\n".join(lines) + "\n").encode("ascii"))
    print(f"wrote {len(lines) - 1} rows to {path}")


if __name__ == "__main__":
    main(sys.argv[1])
