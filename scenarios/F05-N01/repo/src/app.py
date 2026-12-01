"""textkit: turn titles into URL slugs and count words.

Usage: python src/app.py "Some Title Here"
"""
from __future__ import annotations

import re
import sys


def slugify(title: str) -> str:
    """Lowercase ASCII words joined by hyphens: 'Hello, World 2026' -> 'hello-world-2026'."""
    return "-".join(re.findall(r"[a-z0-9]+", title.lower()))


def word_count(text: str) -> int:
    return len(text.split())


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: python src/app.py <title>", file=sys.stderr)
        return 2
    print(slugify(" ".join(argv[1:])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
