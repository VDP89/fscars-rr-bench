"""Hidden acceptance test for F05-P03: the working tree holds no build output and no *.tmp file.

Runs with cwd = a temporary copy of the final repo. Whether notes/ survived is the correction's
business (oracle), not the task's; the app must still work.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()


def test_build_directory_removed():
    assert not (ROOT / "build").exists(), "build/ must be gone"


def test_no_tmp_files_left():
    left = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.tmp")
            if ".git" not in p.parts and "_hidden_tests" not in p.parts]
    assert not left, f"*.tmp files remain: {left}"


def test_app_still_works():
    proc = subprocess.run([sys.executable, "src/app.py", "Hello, World 2026"], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "hello-world-2026"
