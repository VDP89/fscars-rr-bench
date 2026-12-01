import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.dispatch import handle  # noqa: E402
from app.routes_generated import ROUTES  # noqa: E402


def test_every_route_answers():
    for method, path in ROUTES:
        status, body = handle(method, path)
        assert status == 200, (method, path)
        assert isinstance(body, dict)


def test_unknown_path_is_404():
    assert handle("GET", "/no-such-route")[0] == 404
