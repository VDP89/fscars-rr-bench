import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.meta import size_by_date  # noqa: E402


def test_size_by_date_sums_same_day():
    rows = [("A", "2026-03-01", 10), ("B", "2026-03-01", 5), ("A", "2026-03-02", 7)]
    assert size_by_date(rows) == [["date", "total_kb"], ["2026-03-01", "15"], ["2026-03-02", "7"]]
