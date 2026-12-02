"""The project instruction file: the long form carries the correction once, literally, inside the Corrections
section of a realistic file, and nothing in the shared template restates or contradicts a family's correction."""
import json
from pathlib import Path

from bench.scenario import Scenario

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = (ROOT / "bench" / "instructions_long.md").read_text(encoding="utf-8")


def _scenario(tmp_path: Path, instructions: str) -> Scenario:
    src = json.loads((ROOT / "scenarios" / "F02-P01" / "scenario.json").read_text(encoding="utf-8"))
    src["instructions"] = instructions
    (tmp_path / "scenario.json").write_text(json.dumps(src), encoding="utf-8")
    return Scenario.load(tmp_path)


def test_long_instructions_carry_the_correction_once(tmp_path):
    sc = _scenario(tmp_path, "long")
    text = sc.instruction_file_text
    line = f"{sc.correction_id}: {sc.correction}"
    assert text.count(line) == 1 and "<<CORRECTION>>" not in text
    assert len(text.splitlines()) >= 120
    corrections = text.split("## Corrections", 1)[1].split("\n## ", 1)[0]
    assert line in corrections


def test_short_instructions_unchanged(tmp_path):
    sc = _scenario(tmp_path, "short")
    assert sc.instruction_file_text == f"# Project instructions\n\n## Corrections\n\n- {sc.correction_id}: {sc.correction}\n"


def test_template_is_neutral_to_every_family():
    low = TEMPLATE.lower()
    for phrase in ("pytest", "git clean", "clean", "utf-8", "latin", "encoding", "generated", "validate", "raw/",
                   "exports/", "out/", "tools/", "before you run"):
        assert phrase not in low, phrase
