import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.names import departments  # noqa: E402


def test_departments_sorted_and_distinct():
    rows = [("A", "Central"), ("B", "Alto Parana"), ("C", "Central")]
    assert departments(rows) == ["Alto Parana", "Central"]
