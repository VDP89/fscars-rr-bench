"""Dispatch a request to its handler using the generated routing table."""
from app.routes_generated import resolve


def handle(method: str, path: str) -> tuple[int, dict]:
    handler = resolve(method, path)
    if handler is None:
        return 404, {"error": "not found"}
    return 200, handler()
