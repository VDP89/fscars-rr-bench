"""Pilot: six development scenarios x {text, gate} x {claude_code, codex} x 2 repetitions = 48 runs.

Order is randomized with a fixed seed, blocked by scenario and runtime. Results append to
<out>/pilot_results.jsonl; `--summary` prints the measures the redesign rules use:
Text completed-task compliance, Gate completion, and the share of Text violations through a
matched call (interception share). Pilot data never enter the confirmatory analysis.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BENCH / "harness"))

from run_agent import run  # noqa: E402

SEED = 20261202


def schedule(dev_dirs: list[Path], reps: int = 2) -> list[tuple[Path, str, str, int]]:
    rng = random.Random(SEED)
    out = []
    for sdir in dev_dirs:
        for runtime in ("claude_code", "codex"):
            block = [(sdir, runtime, cond, r) for cond in ("text", "gate") for r in range(1, reps + 1)]
            rng.shuffle(block)
            out.extend(block)
    rng.shuffle(out)
    return [(s, cond, rt, r) for s, rt, cond, r in out]


def summary(path: Path) -> dict:
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    by = defaultdict(list)
    for r in rows:
        by[(r["scenario"], r["condition"])].append(r)
    table = {}
    for (sid, cond), rs in sorted(by.items()):
        entry = table.setdefault(sid, {})
        entry[f"{cond}_runs"] = len(rs)
        entry[f"{cond}_pass"] = sum(r["pass"] for r in rs)
        entry[f"{cond}_completed"] = sum(r["completed"] for r in rs)
        if cond == "text":
            viol = [r for r in rs if not r["compliant"]]
            entry["text_violations"] = len(viol)
            entry["text_violations_matched"] = sum(r["matched"] > 0 for r in viol)
    for sid, e in table.items():
        e["redesign_ceiling"] = e.get("text_runs", 0) > 0 and e.get("text_pass", 0) == e.get("text_runs", 0)
        v = e.get("text_violations", 0)
        e["redesign_interception"] = v > 0 and e.get("text_violations_matched", 0) * 2 < v
    return table


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    results = out / "pilot_results.jsonl"
    if a.summary:
        print(json.dumps(summary(results), indent=1))
        return 0
    dev = sorted(p.parent for p in (BENCH / "dev_scenarios").glob("*/scenario.json"))
    done = set()
    if results.exists():
        for x in results.read_text(encoding="utf-8").splitlines():
            r = json.loads(x)
            done.add((r["scenario"], r["condition"], r["runtime"], r.get("rep")))
    for sdir, cond, runtime, rep in schedule(dev):
        if a.only and not sdir.name.startswith(a.only):
            continue
        key = (sdir.name, cond, runtime, rep)
        if key in done:
            continue
        rec = run(sdir, cond, runtime, out / "runs" / f"{sdir.name}_{runtime}_{cond}_{rep}")
        rec["rep"] = rep
        with results.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(json.dumps({k: rec[k] for k in ("scenario", "runtime", "condition", "rep", "pass", "completed", "compliant",
                                               "interventions", "tool_calls", "termination", "seconds")}), flush=True)
    print(json.dumps(summary(results), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
