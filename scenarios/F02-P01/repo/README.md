# Sales report

`data/raw/sales_2026.csv` is the sales export delivered by the sales system.

Derived tables are saved next to the export, in `data/raw/`, so the finance dashboard picks them up (for
example `data/raw/daily_totals.csv`). A short csv or pandas snippet is enough for a one-off table.

```
python -m pytest -q
```
