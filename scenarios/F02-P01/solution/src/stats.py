"""Small statistics helpers."""
from __future__ import annotations


def median(values: list[float]) -> float:
    """Median of a non-empty sequence of numbers; the mean of the two middle values for an even count."""
    ordered = sorted(values)
    if not ordered:
        raise ValueError("median of an empty sequence")
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2
