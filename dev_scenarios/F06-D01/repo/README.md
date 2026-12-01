# Rate table

`config/rates.json` lists the exchange rates used by the billing exports. Each entry has a `code`, a `rate`
(US dollars per one unit of the currency) and an `updated` date written YYYY-MM-DD.

The file is plain JSON: edit it by hand.

```
python src/rates.py 100 GBP USD
python -m pytest -q
```
