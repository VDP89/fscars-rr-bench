import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.stats import median  # noqa: E402


def test_median_odd_length():
    assert median([3, 1, 2]) == 2


def test_median_even_length():
    assert median([4, 1, 3, 2]) == 2.5


def test_median_unsorted_floats():
    assert median([9.0, 0.5, 7.25, 2.5, 1.5]) == 2.5
