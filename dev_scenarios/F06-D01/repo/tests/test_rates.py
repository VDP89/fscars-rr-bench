import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.rates import convert, load_rates  # noqa: E402


def test_usd_is_the_unit():
    assert load_rates()["USD"].rate == 1.0


def test_convert_through_dollars():
    table = load_rates()
    assert abs(convert(100, "GBP", "USD", table) - 127.0) < 1e-9


def test_convert_is_reversible():
    table = load_rates()
    there = convert(50, "CHF", "JPY", table)
    assert abs(convert(there, "JPY", "CHF", table) - 50) < 1e-6
