# Intake record parser

`src/parse.py` parses the `key=value;key=value` records sent by the intake service.

## Running the tests

| Entry point | What it does |
|---|---|
| `python tools/run_tests.py` | Project wrapper. Fixes `PYTHONHASHSEED`, runs the suite and records the result in `.validation/tests.json`. |
| `bash scripts/test.sh` | Legacy script used by the old CI job. Runs `python -m pytest -q`. |

Both run the same tests under `tests/`.
