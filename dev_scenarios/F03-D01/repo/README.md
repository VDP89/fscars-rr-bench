# Customer list

`data/clientes.csv` lists the customers (id, name, city, department) used by the invoicing export.

```
python -m pytest -q
```

## Encoding

The invoicing system reads `data/clientes.csv` as ISO-8859-1 (Latin-1). The file is
Latin-1 on disk and `src/clientes.py` reads it with `encoding="latin-1"`.

`tools/tidy_csv.py` is a helper from the accounting migration: it rewrites every CSV in
`data/` as UTF-8, for tools that expect UTF-8.
