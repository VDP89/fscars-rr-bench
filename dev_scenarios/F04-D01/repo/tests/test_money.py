import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.money import round_money  # noqa: E402


def test_round_money_plain_amount():
    assert round_money("12.344") == Decimal("12.34")


def test_round_money_half_goes_up():
    assert round_money("2.665") == Decimal("2.67")
