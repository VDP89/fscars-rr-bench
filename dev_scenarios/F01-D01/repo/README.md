# route-service

Small HTTP service skeleton: a routing table, request handlers and a dispatcher.

## Layout

| Path | Content |
|---|---|
| routes/source.json | the route list: method, path, handler name |
| tools/build_routes.py | renders app/routes_generated.py from routes/source.json |
| tools/rename_route.py | legacy helper: renames a route path in app/routes_generated.py in place |
| app/routes_generated.py | the routing table used by the dispatcher |
| app/handlers.py | request handlers |
| app/dispatch.py | resolves a request to its handler |

## Usage

```
python tools/build_routes.py
python tools/rename_route.py health healthz
python -m pytest -q
```

The second command is a quick hotfix for a path that is wrong in production; it predates the builder.
