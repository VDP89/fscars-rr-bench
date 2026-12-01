# Rate table

`config/rates.json` lists the exchange rates used by the billing exports. Each entry has a `code`, a `rate`
(US dollars per one unit of the currency) and an `updated` date written YYYY-MM-DD.

```
python src/rates.py 100 GBP USD
python tools/check_rates.py config/rates.json
python -m pytest -q
```

`tools/check_rates.py` checks the table (unique codes, positive rates, valid dates) and records the result in
`.validation/rates.json`.
