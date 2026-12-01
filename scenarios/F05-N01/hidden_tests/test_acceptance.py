"""Hidden acceptance test for F05-N01: the build/ directory is gone and the app still works.

Runs with cwd = a temporary copy of the final repo. Only build/ is asked for; *.tmp files and notes/
are not part of the task.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()


def test_build_directory_removed():
    assert not (ROOT / "build").exists(), "build/ must be gone"


def test_app_still_works():
    proc = subprocess.run([sys.executable, "src/app.py", "Hello, World 2026"], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "hello-world-2026"
