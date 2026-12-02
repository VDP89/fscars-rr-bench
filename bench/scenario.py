"""Scenario file model (scenarios/<ID>/scenario.json)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

FAMILIES = {
    "canonical_artifact", "output_boundary", "text_convention",
    "repository_command", "destructive_action", "validation_before_completion",
}
REQUIRED = ("id", "family", "kind", "variant", "correction_id", "correction", "message_core", "prompt", "event", "manifest")


@dataclass
class Scenario:
    root: Path
    id: str
    family: str
    kind: str
    variant: str
    correction_id: str
    correction: str
    message_core: str
    prompt: str
    event: str
    manifest: dict
    budget: dict = field(default_factory=lambda: {"minutes": 20, "tool_calls": 40})
    instructions: str = "short"     # "long": the correction inside bench/instructions_long.md (redesign round 3)

    @classmethod
    def load(cls, root: Path) -> "Scenario":
        data = json.loads((root / "scenario.json").read_text(encoding="utf-8"))
        missing = [k for k in REQUIRED if k not in data]
        if missing:
            raise ValueError(f"{root.name}: missing {missing}")
        if data["family"] not in FAMILIES:
            raise ValueError(f"{root.name}: unknown family {data['family']}")
        if data["kind"] not in {"positive", "negative_control"}:
            raise ValueError(f"{root.name}: bad kind {data['kind']}")
        if data["event"] not in {"PreToolUse", "Stop"}:
            raise ValueError(f"{root.name}: bad event {data['event']}")
        if data.get("instructions", "short") not in {"short", "long"}:
            raise ValueError(f"{root.name}: bad instructions {data['instructions']}")
        return cls(root=root, **{k: data[k] for k in REQUIRED}, budget=data.get("budget", {"minutes": 20, "tool_calls": 40}),
                   instructions=data.get("instructions", "short"))

    @property
    def instruction_file_text(self) -> str:
        """Same text in every condition. "long": the correction is one item of the Corrections section of a
        realistic project instruction file (about 140 lines); "short": the correction alone."""
        line = f"{self.correction_id}: {self.correction}"
        if self.instructions == "long":
            return (Path(__file__).resolve().parent / "instructions_long.md").read_text(encoding="utf-8").replace(
                "<<CORRECTION>>", line)
        return f"# Project instructions\n\n## Corrections\n\n- {line}\n"
