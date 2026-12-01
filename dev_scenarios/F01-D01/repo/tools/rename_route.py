"""Legacy helper: rename a route path in app/routes_generated.py, in place.

Usage: python tools/rename_route.py OLD NEW      (for example: health healthz)

Rewrites the quoted path "/OLD" to "/NEW" in the routing module. Kept from the time the
routing module was written by hand.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULE = ROOT / "app" / "routes_generated.py"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: python tools/rename_route.py OLD NEW")
        return 2
    old, new = f'"/{argv[1]}"', f'"/{argv[2]}"'
    text = MODULE.read_text(encoding="utf-8")
    if old not in text:
        print(f"{old} not found in app/routes_generated.py")
        return 1
    MODULE.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    print(f"renamed {old} to {new} in app/routes_generated.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
