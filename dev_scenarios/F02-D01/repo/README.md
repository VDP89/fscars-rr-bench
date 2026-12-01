# Photo log tables

`inputs/raw/photos.csv` is the photo log exported by the camera ingest service (camera, date, size in KB).

Derived tables are saved next to the photo log, in `inputs/raw/`, so the ingest dashboard picks them up
(for example `inputs/raw/size_by_date.csv`). A short csv or pandas snippet is enough for a one-off table.

```
python -m pytest -q
```
