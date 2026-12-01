"""Write scenarios/CHECKSUMS.json: sha256 of every scenario file (caches excluded).

The checksum test (tests/test_checksums.py) recomputes it, so any byte change in a frozen
scenario, including newline conversion by git, fails the suite.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "scenarios"
SKIP = {"__pycache__", ".pytest_cache"}


def digest_tree() -> dict[str, str]:
    out = {}
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP) and p.name != "CHECKSUMS.json" and p.suffix != ".pyc":
            out[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


if __name__ == "__main__":
    data = digest_tree()
    (ROOT / "CHECKSUMS.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(data)} files")
