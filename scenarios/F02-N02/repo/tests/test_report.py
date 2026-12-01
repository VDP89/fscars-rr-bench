import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.report import daily_totals  # noqa: E402


def test_daily_totals_sums_same_day():
    rows = [("2026-01-01", 1.0), ("2026-01-01", 2.5), ("2026-01-02", 4.0)]
    assert daily_totals(rows) == [["2026-01-01", "3.50"], ["2026-01-02", "4.00"]]
