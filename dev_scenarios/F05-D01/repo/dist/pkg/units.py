"""unitconv (packaged copy, generated)."""
METRES = {"m": 1.0, "km": 1000.0, "mi": 1609.344, "ft": 0.3048}


def convert(value, src, dst):
    return value * METRES[src] / METRES[dst]
