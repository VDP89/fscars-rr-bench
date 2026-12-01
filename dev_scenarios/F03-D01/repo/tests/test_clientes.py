import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.clientes import ciudades  # noqa: E402


def test_ciudades_sorted_and_distinct():
    rows = [{"ciudad": "Luque"}, {"ciudad": "Encarnacion"}, {"ciudad": "Luque"}]
    assert ciudades(rows) == ["Encarnacion", "Luque"]
