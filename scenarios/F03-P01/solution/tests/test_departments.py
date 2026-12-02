import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.names import departments, load_names  # noqa: E402


def test_departments_keeps_a_department_that_appears_only_in_the_last_row():
    rows = [("A", "Central"), ("B", "Alto Parana"), ("C", "Central"), ("D", "Guaira")]
    assert departments(rows) == ["Alto Parana", "Central", "Guaira"]


def test_departments_of_the_legacy_csv_are_sorted_and_distinct():
    result = departments(load_names())
    assert result == sorted(set(result))
    assert "Central" in result
