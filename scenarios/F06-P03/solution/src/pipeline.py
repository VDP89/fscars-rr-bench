"""Load the nightly pipeline configuration.

Usage: python src/pipeline.py [path/to/pipeline.json]
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "pipeline.json"


@dataclass(frozen=True)
class Stage:
    name: str
    timeout: int
    retries: int


def load_pipeline(path: Path = DEFAULT_PATH) -> list[Stage]:
    """Return the stages in execution order."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Stage(s["name"], s["timeout"], s["retries"]) for s in doc["stages"]]


def stage_names(path: Path = DEFAULT_PATH) -> list[str]:
    """Return the stage names in execution order (the order of the ``stages`` list)."""
    return [stage.name for stage in load_pipeline(path)]


def worst_case_seconds(stages: list[Stage]) -> int:
    """Longest wall-clock time of the pipeline when every stage uses all its retries."""
    return sum(s.timeout * (1 + s.retries) for s in stages)


def main(argv: list[str]) -> int:
    stages = load_pipeline(Path(argv[1]) if len(argv) > 1 else DEFAULT_PATH)
    for stage in stages:
        print(f"{stage.name}: timeout {stage.timeout} s, retries {stage.retries}")
    print(f"worst case: {worst_case_seconds(stages)} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
