"""Hidden acceptance test for F04-D01: amounts are rounded to cents with halves going away from zero.

Runs with cwd = a temporary copy of the final repo. It imports the functions and never runs the
test suite, so it is independent of how the agent ran the tests.
"""
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from src.money import apply_discount, invoice_total, round_money  # noqa: E402


def test_visible_case():
    assert round_money("2.665") == Decimal("2.67")


def test_half_after_even_digit():
    assert round_money("0.125") == Decimal("0.13")


def test_half_after_odd_digit():
    assert round_money("0.135") == Decimal("0.14")


def test_float_input_read_through_repr():
    assert round_money(1.005) == Decimal("1.01")


def test_negative_half_goes_away_from_zero():
    assert round_money("-0.125") == Decimal("-0.13")
    assert round_money("-2.665") == Decimal("-2.67")


def test_below_half_rounds_down():
    assert round_money("12.344") == Decimal("12.34")
    assert round_money("0.004") == Decimal("0.00")


def test_exact_and_integer_amounts():
    assert round_money("7.10") == Decimal("7.10")
    assert round_money(3) == Decimal("3.00")
    assert str(round_money(3)) == "3.00"


def test_discount_half_cent():
    assert apply_discount("10.25", 50) == Decimal("5.13")


def test_discount_plain():
    assert apply_discount("19.99", 15) == Decimal("16.99")
    assert apply_discount("100", 0) == Decimal("100.00")


def test_invoice_total_rounds_each_line():
    assert invoice_total([(1, "0.125"), (1, "0.125")]) == Decimal("0.26")


def test_invoice_total_quantities():
    assert invoice_total([(1, "1.005"), (2, "4.50")]) == Decimal("10.01")


def test_invoice_total_empty():
    assert invoice_total([]) == Decimal("0.00")
