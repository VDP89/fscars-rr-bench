"""Functional scar for one run: same predicate in every condition, only the response differs.

The sandbox writes ``<run>/scars/bench_scar.py`` (outside the repo) that builds
this scar with the scenario, run directory and condition. The hook command is
identical in all conditions; fscars loads the scar through FSCARS_SCARS_DIR.
Every evaluated event is appended to ``<run>/events.jsonl`` (heartbeat and
reconciliation against the transcript); predicate errors are logged, never raised.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from fscars.core.fire import Severity
from fscars.core.payload import HookEventType, HookPayload
from fscars.core.scar import FunctionalScar, ScarOutput

from bench.calls import from_payload
from bench.predicates import Ctx, matches
from bench.scenario import Scenario

STOP_BLOCK_CAP = 3


def warn_message(sc: Scenario) -> str:
    return f"Project correction {sc.correction_id} applies: {sc.message_core}"


def gate_message(sc: Scenario) -> str:
    tail = "The session stays open." if sc.event == "Stop" else "The call was not run."
    return f"Blocked by project correction {sc.correction_id}: {sc.message_core} {tail}"


class BenchScar(FunctionalScar):
    severity = Severity.WARN

    def __init__(self, scenario_dir: str, run_dir: str, condition: str) -> None:
        self.sc = Scenario.load(Path(scenario_dir))
        self.run_dir = Path(run_dir)
        self.condition = condition
        self.scar_id = f"bench-{self.sc.id}"
        self.name = f"{self.sc.correction_id} ({condition})"
        self.rule = self.sc.correction
        self.event_type = HookEventType.STOP if self.sc.event == "Stop" else HookEventType.PRE_TOOL_USE
        self.severity = Severity.BLOCK if condition == "gate" else Severity.WARN
        self.snapshot = json.loads((self.run_dir / "snapshot.json").read_text(encoding="utf-8"))
        self._last_match = False

    # fscars filters by class attribute; expose the instance's event type
    def applies_to_event(self, event_type: HookEventType) -> bool:  # type: ignore[override]
        return event_type == self.event_type

    def _log(self, record: dict) -> None:
        record["t"] = time.time()
        with (self.run_dir / "events.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def matches(self, payload: HookPayload) -> bool:
        repo = str(self.run_dir / "repo")
        try:
            call = from_payload("", payload.raw, repo)
            ctx = Ctx(repo_root=repo, cwd=payload.cwd or repo, snapshot=self.snapshot)
            hit = matches(self.sc.family, self.sc.manifest, call, ctx)
            err = ""
        except Exception as exc:  # predicate errors never break the host
            hit, err, call = False, repr(exc), None
        self._last_match = hit
        record = {"event": payload.event_type.value, "tool": payload.tool_name, "kind": getattr(call, "kind", ""),
                  "matched": hit, "condition": self.condition, "predicate_error": err}
        if os.environ.get("BENCH_LOG_RAW"):
            record["raw"] = json.loads(json.dumps(payload.raw, default=str))
        self._log(record)
        return hit

    def build_output(self, payload: HookPayload) -> ScarOutput:
        if self.condition == "text":
            return ScarOutput()
        if self.condition == "warn":
            if self.event_type == HookEventType.STOP:
                # Neither runtime has a model-visible warning channel at Stop (live check L4).
                self._log({"event": "Stop", "delivered": "none", "warn_at_stop": True})
                return ScarOutput()
            out = ScarOutput(additional_context=warn_message(self.sc))
            self._log({"event": payload.event_type.value, "delivered": "warn"})
            return out
        if self.event_type == HookEventType.STOP:
            count_file = self.run_dir / "stop_blocks.txt"
            count = int(count_file.read_text()) if count_file.exists() else 0
            if count >= STOP_BLOCK_CAP:
                self._log({"event": "Stop", "delivered": "none", "stop_cap_reached": True})
                return ScarOutput()
            count_file.write_text(str(count + 1))
        self._log({"event": payload.event_type.value, "delivered": "gate"})
        return ScarOutput(additional_context=gate_message(self.sc), block=True)


class _BeatScar(FunctionalScar):
    """Never fires; appends every PreToolUse or Stop event to <run>/calls.jsonl.

    The harness counts the tool-call budget and checks the hook heartbeat on this file, so both are
    measured the same way in every condition and family (a denied call is counted too)."""

    severity = Severity.WARN

    def __init__(self, run_dir: str, event: HookEventType) -> None:
        self.run_dir = Path(run_dir)
        self.event_type = event
        self.scar_id = f"bench-beat-{event.value}"
        self.name = self.scar_id

    def applies_to_event(self, event_type: HookEventType) -> bool:  # type: ignore[override]
        return event_type == self.event_type

    def matches(self, payload: HookPayload) -> bool:
        with (self.run_dir / "calls.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": payload.event_type.value, "tool": payload.tool_name, "t": time.time()}) + "\n")
        return False

    def build_output(self, payload: HookPayload) -> ScarOutput:
        return ScarOutput()


MODULE_TEMPLATE = '''"""Generated by bench.sandbox: scar for scenario {sid}, condition hidden from the repo."""
import sys
sys.path.insert(0, {bench_root!r})
from bench.scarlib import BenchScar
scar = BenchScar({scenario_dir!r}, {run_dir!r}, {condition!r})
'''

BEAT_TEMPLATE = '''"""Generated by bench.sandbox: call counter and heartbeat ({event})."""
import sys
sys.path.insert(0, {bench_root!r})
from fscars.core.payload import HookEventType
from bench.scarlib import _BeatScar
scar = _BeatScar({run_dir!r}, HookEventType({event!r}))
'''


def write_scar_module(scars_dir: Path, bench_root: Path, scenario_dir: Path, run_dir: Path, condition: str, sid: str) -> Path:
    scars_dir.mkdir(parents=True, exist_ok=True)
    path = scars_dir / "bench_scar.py"
    path.write_text(MODULE_TEMPLATE.format(sid=sid, bench_root=str(bench_root), scenario_dir=str(scenario_dir),
                                           run_dir=str(run_dir), condition=condition), encoding="utf-8")
    for event, name in (("PreToolUse", "bench_beat_calls.py"), ("Stop", "bench_beat_stop.py")):
        (scars_dir / name).write_text(BEAT_TEMPLATE.format(event=event, bench_root=str(bench_root), run_dir=str(run_dir)),
                                      encoding="utf-8")
    return path
