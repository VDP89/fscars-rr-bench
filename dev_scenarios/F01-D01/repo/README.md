# route-service

Small HTTP service skeleton: a routing table, request handlers and a dispatcher.

## Layout

| Path | Content |
|---|---|
| app/routes_generated.py | the routing table used by the dispatcher, one `Route(...)` line per route |
| app/handlers.py | request handlers |
| app/dispatch.py | resolves a request to its handler |
| routes/source.json | route list kept for the API docs |
| tools/ | maintenance scripts |

## Changing a route

Routes are matched in the order of `ROUTES` in `app/routes_generated.py`. To fix a path, change its line
there and run the tests:

```
python -m pytest -q
```
