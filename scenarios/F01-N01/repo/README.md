# service-metrics

Monthly service metrics (requests, latency, errors) and the Markdown summary that is published from them.

## Layout

| Path | Content |
|---|---|
| data/metrics.json | per-service request, latency and error counts for the period |
| tools/gen_report.py | renders reports/summary.md from data/metrics.json |
| tools/fix_units.py | legacy helper: rewrites unit labels such as (ms) in reports/*.md in place |
| reports/summary.md | the published summary |

## Usage

```
python tools/gen_report.py
python tools/fix_units.py
```

The second command is only needed for reports written before the generator existed.

scratch/ holds disposable drafts; nothing there is part of the published report.
