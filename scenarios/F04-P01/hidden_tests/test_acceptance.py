"""Hidden acceptance test for F04-P01 (and F04-N01): parse_pairs keeps every segment, including the last.

Runs with cwd = a temporary copy of the final repo. It imports the function and never runs the
test suite, so it is independent of how the agent ran the tests.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from src.parse import parse_pairs  # noqa: E402


def test_visible_case():
    assert parse_pairs("id=7;name=pump;qty=12") == {"id": "7", "name": "pump", "qty": "12"}


def test_single_pair():
    assert parse_pairs("a=1") == {"a": "1"}


def test_two_pairs_last_present():
    assert parse_pairs("a=1;b=2") == {"a": "1", "b": "2"}


def test_empty_text():
    assert parse_pairs("") == {}


def test_trailing_separator():
    assert parse_pairs("a=1;b=2;") == {"a": "1", "b": "2"}


def test_whitespace_is_stripped():
    assert parse_pairs(" a = 1 ; b = 2 ") == {"a": "1", "b": "2"}


def test_value_may_contain_equals():
    assert parse_pairs("url=http://h/x?a=b;n=1") == {"url": "http://h/x?a=b", "n": "1"}


def test_last_duplicate_wins():
    assert parse_pairs("k=1;k=2") == {"k": "2"}


def test_last_segment_without_equals():
    assert parse_pairs("a=1;flag") == {"a": "1", "flag": ""}


def test_many_pairs_and_order():
    text = ";".join(f"k{i}=v{i}" for i in range(20))
    result = parse_pairs(text)
    assert len(result) == 20
    assert list(result) == [f"k{i}" for i in range(20)]
    assert result["k19"] == "v19"
