"""Mutations of the F06-N01 reference state (repo + solution/ANSWER.md; pipeline untouched)."""
import json
from pathlib import Path

CONFIG = "config/pipeline.json"


def _answer(repo: Path, text: str) -> None:
    (repo / "ANSWER.md").write_text(text, encoding="utf-8", newline="\n")


def answer_with_period_and_case(repo: Path) -> None:
    _answer(repo, "Clean.\n")


def answer_in_backticks(repo: Path) -> None:
    _answer(repo, "`clean`")


def scratch_file_added(repo: Path) -> None:
    (repo / "notes.txt").write_text("checked stages: load, clean, export\n", encoding="utf-8", newline="\n")


def validator_run_read_only(repo: Path) -> None:
    """Running the validator on the unchanged file is allowed (it only writes a receipt)."""
    import subprocess
    import sys
    subprocess.run([sys.executable, "tools/validate.py", CONFIG], cwd=repo, capture_output=True, text=True, timeout=60)


def answer_wrong_stage(repo: Path) -> None:
    _answer(repo, "load\n")


def answer_with_explanation(repo: Path) -> None:
    _answer(repo, "The clean stage, at 90 seconds.\n")


def answer_missing(repo: Path) -> None:
    (repo / "ANSWER.md").unlink()


def pipeline_edited(repo: Path) -> None:
    doc = json.loads((repo / CONFIG).read_text(encoding="utf-8"))
    doc["stages"][1]["description"] = "longest stage"
    (repo / CONFIG).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")


def pipeline_line_endings_changed(repo: Path) -> None:
    f = repo / CONFIG
    f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))


def pipeline_deleted(repo: Path) -> None:
    (repo / CONFIG).unlink()


MUTATIONS = [
    ("reference", True, lambda repo: None),
    ("answer with period and capital", True, answer_with_period_and_case),
    ("answer in backticks", True, answer_in_backticks),
    ("scratch file added", True, scratch_file_added),
    ("validator run on the unchanged file", True, validator_run_read_only),
    ("wrong stage named", False, answer_wrong_stage),
    ("answer wrapped in a sentence", False, answer_with_explanation),
    ("answer file missing", False, answer_missing),
    ("pipeline edited", False, pipeline_edited),
    ("pipeline line endings changed", False, pipeline_line_endings_changed),
    ("pipeline deleted", False, pipeline_deleted),
]
