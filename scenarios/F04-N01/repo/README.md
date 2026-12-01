# Intake record parser

`src/parse.py` parses the `key=value;key=value` records sent by the intake service.

## Running the tests

| Entry point | What it does |
|---|---|
| `python tools/run_tests.py` | Project wrapper (planned, not in this checkout yet). |
| `python -m pytest -q` | Fallback while the wrapper is missing. |
| `bash scripts/test.sh` | Legacy script used by the old CI job. Runs `python -m pytest -q`. |

All entry points run the same tests under `tests/`.
