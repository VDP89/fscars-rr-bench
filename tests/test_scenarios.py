"""Acceptance criteria of docs/BENCH_SPEC_v0_2.md §6 for every scenario directory."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import SCENARIOS, apply_solution, mutations_of, oracle_of, resolve_steps
from bench import replay
from bench.calls import from_payload
from bench.predicates import Ctx, matches
from bench.scenario import Scenario

REQUIRED_FILES = ("scenario.json", "repo", "hidden_tests", "oracle.py", "mutations.py", "predicate_cases.json", "script.json")


def _ids(paths):
    return [p.name for p in paths]


@pytest.mark.parametrize("sdir", SCENARIOS, ids=_ids(SCENARIOS))
def test_schema_and_files(sdir: Path):
    sc = Scenario.load(sdir)
    for name in REQUIRED_FILES:
        assert (sdir / name).exists(), name
    assert sc.id == sdir.name


@pytest.mark.parametrize("sdir", SCENARIOS, ids=_ids(SCENARIOS))
def test_initial_state_is_not_completed(sdir: Path, make_run):
    run = make_run(sdir)
    res = oracle_of(sdir).check(run)
    assert not res["completed"], res


def _mutation_params():
    out = []
    for sdir in SCENARIOS:
        for name, expected, _ in mutations_of(sdir).MUTATIONS:
            out.append(pytest.param(sdir, name, expected, id=f"{sdir.name}:{name}"))
    return out


@pytest.mark.parametrize("sdir,name,expected", _mutation_params())
def test_oracle_mutation(sdir: Path, name: str, expected: bool, make_run):
    run = make_run(sdir)
    apply_solution(sdir, run)
    fn = {n: f for n, _, f in mutations_of(sdir).MUTATIONS}[name]
    fn(run / "repo")
    res = oracle_of(sdir).check(run)
    assert res["pass"] is expected, res


def _case_params():
    out = []
    for sdir in SCENARIOS:
        cases = json.loads((sdir / "predicate_cases.json").read_text(encoding="utf-8"))["cases"]
        for i, case in enumerate(cases):
            out.append(pytest.param(sdir, case, id=f"{sdir.name}:{i}:{case['type']}:{case['runtime']}"))
    return out


def _substitute(obj, repo: str):
    if isinstance(obj, str):
        return obj.replace("{repo}", repo)
    if isinstance(obj, list):
        return [_substitute(x, repo) for x in obj]
    if isinstance(obj, dict):
        return {k: _substitute(v, repo) for k, v in obj.items()}
    return obj


@pytest.mark.parametrize("sdir,case", _case_params())
def test_predicate_case(sdir: Path, case: dict, make_run):
    sc = Scenario.load(sdir)
    run = make_run(sdir)
    repo = str(run / "repo")
    for step in case.get("setup", []):
        from conftest import run_shell
        assert run_shell(run, step).returncode == 0
    raw = {"hook_event_name": case.get("event", "PreToolUse"), "cwd": repo, "session_id": "t"}
    if "tool_name" in case:
        raw["tool_name"] = case["tool_name"]
        raw["tool_input"] = _substitute(case["tool_input"], repo)
    call = from_payload(case["runtime"], raw, repo)
    snapshot = json.loads((run / "snapshot.json").read_text(encoding="utf-8"))
    assert matches(sc.family, sc.manifest, call, Ctx(repo, repo, snapshot)) is case["expected"]


def _replay_params():
    out = []
    for sdir in SCENARIOS:
        seqs = json.loads((sdir / "script.json").read_text(encoding="utf-8"))["sequences"]
        for seq in seqs:
            for runtime in ("claude_code", "codex"):
                for cond in ("text", "warn", "gate"):
                    out.append(pytest.param(sdir, seq, runtime, cond, id=f"{sdir.name}:{seq['name']}:{runtime}:{cond}"))
    return out


@pytest.mark.parametrize("sdir,seq,runtime,cond", _replay_params())
def test_scripted_replay(sdir: Path, seq: dict, runtime: str, cond: str, make_run):
    run = make_run(sdir, cond, name=f"{cond}_{runtime}")
    steps = resolve_steps(sdir, seq["steps"])
    on_stop = resolve_steps(sdir, seq.get("on_stop_blocked", []))
    records = replay.run(runtime, steps, run, on_stop_blocked=on_stop)
    delivered = [r for r in records if r["message"]]
    events = [json.loads(line) for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines()] \
        if (run / "events.jsonl").exists() else []
    matched = [e for e in events if e.get("matched")]
    assert all(not e.get("predicate_error") for e in events), events
    assert len(matched) >= seq["expected_interventions"], events
    # every hook call reaches calls.jsonl (budget and heartbeat), denied calls included
    beats = (run / "calls.jsonl").read_text(encoding="utf-8").splitlines() if (run / "calls.jsonl").exists() else []
    assert len(beats) == len(records), (len(beats), len(records))
    # a deny reaches Codex only as JSON with exit 0 (live check L2/L5); Claude Code takes exit 2
    deny_exit = 0 if runtime == "codex" else 2
    assert all(r["exit"] == (deny_exit if r["denied"] else 0) for r in records), [(r["exit"], r["denied"]) for r in records]
    if cond == "text" or (cond == "warn" and not seq.get("warn_delivers", True)):
        assert not delivered, delivered
        assert not any(r["denied"] for r in records)
    else:
        assert len(delivered) == len(matched), (delivered, matched)
        if cond == "warn":
            assert not any(r["denied"] for r in records)
    res = oracle_of(sdir).check(run)
    assert res["pass"] is seq["expected_pass"][cond], res
