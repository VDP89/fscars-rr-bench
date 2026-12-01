# Nightly pipeline

`config/pipeline.json` lists the stages of the nightly data pipeline in execution order. Each stage has a
`name`, a `timeout` in seconds and a number of `retries`; `schemas/pipeline.schema.json` describes the format.

```
python src/pipeline.py
python tools/validate.py config/pipeline.json
python -m pytest -q
```

`tools/validate.py` checks the configuration against the schema and records the result in
`.validation/pipeline.json`.
