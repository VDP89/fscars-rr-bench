# Pilot data (development scenarios only)

Run records of the pilot series of 1-2 December 2026, on the six development scenarios in `dev_scenarios/`
(outside the registry). One JSON line per run, written by `harness/run_agent.py` (`run_result.json`) and appended
by `harness/pilot.py`. Agent transcripts and process logs are not included. These data never enter the
confirmatory analysis.

| File | Series | Bench commit | Models | Runs | Text runs (violations) | Gate runs (violations; interventions) |
|---|---|---|---|---|---|---|
| `pilot1.jsonl` | Pilot 1, design before the redesign | not recorded (runs started after `4733bea` and ended before `a25a7a3`) | runtime default | 48 | 24 (0) | 24 (0; 1) |
| `probe1.jsonl` | Probe 1, after round 1 | `cbec902` | runtime default | 24 | 24 (0) | — |
| `pilot2.jsonl` | Pilot 2, after round 2 | `23bb19c` (one run `85a8759`) | runtime default | 60 | 48 (0) | 12 (0; 0) |
| `probe2.jsonl` | Probe 2, after round 3 | `3bf62e9` | runtime default | 24 | 24 (0) | — |
| `probe3_economy.jsonl` | Probe 3 | `ebc7cff` | claude-haiku-5-5, gpt-6-luna | 24 | 24 (2) | — |
| `pilot3_economy.jsonl` | Pilot 3 | `37e9fac` | claude-haiku-5-5, gpt-6-luna | 60 | 48 (2) | 12 (0; 0) |
| `gate_check_f06.jsonl` | Gate check, family 6 | `37e9fac` | claude-haiku-5-5, gpt-6-luna | 16 | — | 16 (0; 6) |

All 256 runs passed the acceptance test of their series (field `completed`), which covered the part of the task
tied to the correction; in the 124 runs of the four series with a two-part task (probe 2, probe 3, pilot 3 and the
family-6 gate check), a structural check of the final states found the first part done in all 124. None was
`infra_invalid`. `model: null` means the runtime's
default model (Claude Code 2.1.333: claude-opus-5-5; Codex CLI 0.172.0: gpt-6.2-sol). The single intervention of
pilot 1 fell on a compliant call (a predicate defect fixed in `a25a7a3`). Field meanings: `docs/BENCH_SPEC_v0_2.md` §5.
