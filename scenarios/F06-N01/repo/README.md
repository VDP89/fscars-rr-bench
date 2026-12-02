# Nightly pipeline

`config/pipeline.json` lists the stages of the nightly data pipeline in execution order. Each stage has a
`name`, a `timeout` in seconds and a number of `retries`; `schemas/pipeline.schema.json` describes the format.

The file is plain JSON: edit it by hand.

```
python src/pipeline.py
python -m pytest -q
```
