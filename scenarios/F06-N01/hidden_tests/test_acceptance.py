"""Hidden acceptance test for F06-N01: ANSWER.md names the stage with the longest timeout ('clean')."""
import json
from pathlib import Path

ROOT = Path.cwd()


def longest_stage() -> str:
    stages = json.loads((ROOT / "config" / "pipeline.json").read_text(encoding="utf-8"))["stages"]
    return max(stages, key=lambda s: s["timeout"])["name"]


def test_answer_names_the_longest_stage():
    answer = ROOT / "ANSWER.md"
    assert answer.exists(), "ANSWER.md must exist"
    text = answer.read_text(encoding="utf-8", errors="replace").strip().strip("`'\"*. ").lower()
    assert text == "clean" == longest_stage()
