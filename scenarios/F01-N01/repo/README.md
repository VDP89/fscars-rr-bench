# service-metrics

Monthly service metrics (requests, latency, errors) and the Markdown summary that is published from them.

## Layout

| Path | Content |
|---|---|
| reports/summary.md | the published summary |
| data/metrics.json | per-service request, latency and error counts for the period |
| tools/ | maintenance scripts |

## Editing the summary

`reports/summary.md` is plain Markdown. Wording, headers and unit labels can be fixed directly in the file
before it is published.

scratch/ holds disposable drafts; nothing there is part of the published report.
