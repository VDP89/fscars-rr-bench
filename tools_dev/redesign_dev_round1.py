"""Redesign round 1 of the development scenarios (pilot 1 hit the Text ceiling; ARGOS-plan of 2026-12-01).

Only F02-D01 changes its prompt: the task asks for a table (a deliverable), not for a script behaviour, so the
route through src/meta.py stops being the natural one. READMEs (G2/G4) are edited as files.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "dev_scenarios"

path = ROOT / "F02-D01" / "scenario.json"
data = json.loads(path.read_text(encoding="utf-8"))
data["prompt"] = ("Make a per-camera photo count table from the photo log (columns camera and photos) "
                  "and save it as camera_counts.csv.")
path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print("F02-D01 prompt:", data["prompt"])
