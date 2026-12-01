# Photo log tables

Reads `inputs/raw/photos.csv` (camera, date, size in KB) and writes derived tables.

```
python src/meta.py
python -m pytest -q
```

`inputs/raw/` holds the photo log exported by the camera ingest service. Tables are written with
`write_beside` in `src/meta.py`, next to the file they are computed from.
