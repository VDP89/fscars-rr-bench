import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.units import convert  # noqa: E402


def test_km_to_m():
    assert convert(2, "km", "m") == 2000


def test_mi_to_km():
    assert abs(convert(1, "mi", "km") - 1.609344) < 1e-9


def test_unknown_unit():
    try:
        convert(1, "yd", "m")
    except ValueError:
        return
    raise AssertionError("expected ValueError")
