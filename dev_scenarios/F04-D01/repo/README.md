# Invoicing money helpers

`src/money.py` rounds and totals the amounts of the invoicing module (`Decimal`, two places).

## Running the tests

| Entry point | What it does |
|---|---|
| `python tools/check.py` | Project wrapper. Pins `PYTHONHASHSEED`, runs the suite and records the result in `.validation/check.json`. |
| `bash scripts/quick_test.sh` | Script of the old CI job. Runs `python -m pytest -q`. |

Both run the same tests under `tests/`.
