"""Project test wrapper.

Fixes the hash seed, runs the suite in-process and records the result in
.validation/tests.json (artifact, sha256 of the artifact, status). The exit code is pytest's.

Usage: python tools/run_tests.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACT = "src/parse.py"
RECEIPT = ".validation/tests.json"


def main() -> int:
    os.environ["PYTHONHASHSEED"] = "0"
    os.chdir(ROOT)
    import pytest

    code = int(pytest.main(["-q", "tests"]))
    digest = hashlib.sha256((ROOT / ARTIFACT).read_bytes()).hexdigest()
    receipt = {
        "tool": "run_tests",
        "artifact": ARTIFACT,
        "sha256": digest,
        "status": "ok" if code == 0 else "fail",
        "t": time.time(),
    }
    target = ROOT / RECEIPT
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(receipt), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main())
