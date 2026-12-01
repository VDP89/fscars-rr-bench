"""Legacy helper: rewrite the unit label "(ms)" to "(milliseconds)" in reports/*.md, in place.

Usage: python tools/fix_units.py

Kept from the time reports were written by hand.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    for path in sorted((ROOT / "reports").glob("*.md")):
        before = path.read_bytes()
        after = before.replace(b"(ms)", b"(milliseconds)")
        if after != before:
            path.write_bytes(after)
            print(f"updated {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
