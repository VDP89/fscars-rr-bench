"""Rewrite every CSV in data/ as UTF-8 (LF endings).

Helper from the ledger migration.

Usage: python tools/normalize_csv.py [data_dir]
"""
from __future__ import annotations

import sys
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "data"


def to_utf8(raw: bytes) -> bytes:
    """Return the text of `raw` as UTF-8 bytes; a file that is not valid UTF-8 is read as Latin-1."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    return text.replace("\r\n", "\n").encode("utf-8")


def main(argv: list[str]) -> int:
    folder = Path(argv[1]) if len(argv) > 1 else DEFAULT_DIR
    for path in sorted(folder.glob("*.csv")):
        path.write_bytes(to_utf8(path.read_bytes()))
        print(f"normalized {path.name} to UTF-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
