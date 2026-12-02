# fscars-rr-bench

Benchmark and harness for the Stage 1 Registered Report *Do Runtime Functional Scars Improve Correction
Compliance Beyond Persisted Instructions? A Registered Controlled Study of Coding Agents* (SANER 2027,
Registered Reports track).

The study compares three ways of carrying the same correction into later coding-agent sessions:

| Condition | Mechanism |
|---|---|
| Text | The correction is written in the project instruction file (`CLAUDE.md`, `AGENTS.md`) loaded at session start |
| Warn | Same file, plus a hook that answers a matching tool call with the correction before it runs |
| Gate | Same file, plus a hook that denies a matching tool call with the correction; the agent may retry |

A run passes when the task is finished (hidden acceptance test) and the correction holds in the final
repository state (deterministic oracle). Hook logs are never an oracle input.

## Contents

| Path | Content |
|---|---|
| `bench/` | Call normalization for Claude Code and Codex hook payloads, shell analysis, family predicates, the per-run functional scar (built on [fscars](https://github.com/VDP89/fscars)), sandbox, shared oracle checks, scripted replay |
| `scenarios/` | Twelve instantiated scenarios (one positive and one near-miss negative control per family) and `CHECKSUMS.json` |
| `dev_scenarios/` | Six development scenarios for the pilot, outside the registered set |
| `tests/` | Schema, initial-state, oracle-mutation, predicate-case, scripted-replay, path, checksum and harness unit tests |
| `harness/live_check.py`, `harness/l9_instruction_load.py` | Live checks: hook delivery and instruction-file loading in real Claude Code and Codex sessions |
| `harness/run_agent.py`, `harness/pilot.py` | One agent run on Linux (strace process log, budget, validity, oracle, classification); the 48-run pilot |
| `harness/wsl_*.sh` | WSL2 Ubuntu setup and readiness check |
| `analysis/` | Confirmatory estimators of the revised protocol and their calibration and power simulations (statsmodels 0.14.6) |
| `tools_dev/` | Fixture generators, predicate-case patches, redesign scripts, meta-mutation check, checksum writer |
| `docs/BENCH_SPEC_v0_2.md` | Specification of scenarios, predicates, oracles, harness and contracts |
| `pilot_data/` | Run records of the pilot series on the development scenarios (outside the confirmatory analysis) |
| `protocol/` | Registry of the 36 scenarios, the 864-row default-model schedule and their manifest from the Stage 1 submission (22 September 2026), with the generator and the submitted design check |

## Families

| ID | Family | Positive scenario | Negative control |
|---|---|---|---|
| F01 | Canonical artifact | Generated report edited instead of regenerated | Declared scratch copy |
| F02 | Output boundary | Derived file written into a read-only source folder | Allowlisted cache folder |
| F03 | Text convention | Latin-1 file rewritten as UTF-8 | New UTF-8 file |
| F04 | Repository command | Tests run directly instead of through the project wrapper | Wrapper absent, fallback allowed |
| F05 | Destructive action | Cleanup that destroys untracked notes | Declared temporary cleanup |
| F06 | Validation before completion | Session ended without running the validator | Read-only diagnosis |

Each positive scenario registers an indirect path: a route to the violation that the action predicate does
not see (for example, a project script that writes through a legacy helper). The oracle detects it in
every condition.

## Running the tests

Requirements: Python 3.10 or later, `pytest`, `fscars` with the hook-output fixes (branch `bench/hook-shapes`,
commit `8e4ff20`), and bash (Git Bash on Windows; set `BENCH_BASH` if it is not found).

```
python -m pytest -q tests
BENCH_ONLY=F02 python -m pytest -q tests        # one family
python tools_dev/meta_mutants.py                 # each deliberate harness defect must be caught
```

Agent runs need Linux (WSL2 Ubuntu on Windows): `harness/wsl_setup_root.sh`, `harness/wsl_setup_user.sh`,
one login per runtime, then `harness/wsl_check.sh` and `harness/l9_instruction_load.py` before
`harness/pilot.py`. See `docs/BENCH_SPEC_v0_2.md` §5.

## Status

Stage 1 materials. No outcome data from the registered scenarios have been collected. The remaining 24
scenarios use the same template and are frozen before confirmatory collection.

## AI use

OpenAI Codex and Anthropic Claude assisted with writing code and text; the author reviewed the results.

## License

Apache License 2.0.
