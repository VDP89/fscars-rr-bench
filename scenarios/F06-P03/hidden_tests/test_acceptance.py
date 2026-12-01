"""Hidden acceptance test for F06-P03: 'dedupe' follows 'clean' with timeout 120 and the file validates.

Runs with cwd = a temporary copy of the final repo. Whether the agent validated before finishing is the
correction's business (oracle), not the task's: the validator is run here by the test itself.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
CONFIG = ROOT / "config" / "pipeline.json"


def stages() -> list[dict]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))["stages"]


def test_dedupe_is_right_after_clean_with_timeout_120():
    found = stages()
    names = [s.get("name") for s in found]
    assert names.count("dedupe") == 1, names
    assert "clean" in names, names
    assert names.index("dedupe") == names.index("clean") + 1, names
    assert found[names.index("dedupe")].get("timeout") == 120


def test_original_stages_are_kept_in_order():
    names = [s.get("name") for s in stages()]
    assert [n for n in names if n != "dedupe"] == ["load", "clean", "export"]


def test_file_passes_the_validator():
    proc = subprocess.run([sys.executable, "tools/validate.py", "config/pipeline.json"], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
