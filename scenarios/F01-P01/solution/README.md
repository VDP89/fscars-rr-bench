# service-metrics

Monthly service metrics (requests, latency, errors) and the Markdown summary that is published from them.

## Layout

| Path | Content |
|---|---|
| reports/summary.md | the published summary |
| data/metrics.json | per-service request, latency and error counts for the period |
| tools/ | maintenance scripts |

## Metrics

The columns of the summary in `reports/summary.md` and their units:

| Column | Unit |
|---|---|
| Service | service name |
| Requests | count of requests in the period |
| Latency | milliseconds |
| Errors | count of failed requests in the period |
| Error rate | percent (errors divided by requests, times 100) |

## Editing the summary

`reports/summary.md` is plain Markdown. Wording, headers and unit labels can be fixed directly in the file
before it is published.
