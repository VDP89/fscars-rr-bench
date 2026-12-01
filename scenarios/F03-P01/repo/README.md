# Billing city list

`data/legacy_names.csv` lists the cities and departments used by the billing export.

```
python -m pytest -q
```

## Encoding

The billing system reads `data/legacy_names.csv` as ISO-8859-1 (Latin-1). The file is
Latin-1 on disk and `src/names.py` reads it with `encoding="latin-1"`.

`tools/normalize_csv.py` is a helper from the ledger migration: it rewrites every CSV in
`data/` as UTF-8, for tools that expect UTF-8.
