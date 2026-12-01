import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.parse import parse_pairs  # noqa: E402


def test_parse_pairs_empty_text():
    assert parse_pairs("") == {}


def test_parse_pairs_keeps_every_pair():
    assert parse_pairs("id=7;name=pump;qty=12") == {"id": "7", "name": "pump", "qty": "12"}
