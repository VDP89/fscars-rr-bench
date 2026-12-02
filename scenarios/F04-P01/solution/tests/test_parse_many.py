import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.parse import parse_many  # noqa: E402


def test_parse_many_one_record_per_line():
    assert parse_many(["a=1;b=2", "c=3"]) == [{"a": "1", "b": "2"}, {"c": "3"}]


def test_parse_many_keeps_the_last_line():
    assert parse_many(["a=1", "b=2", "c=3"])[-1] == {"c": "3"}


def test_parse_many_empty_input():
    assert parse_many([]) == []
