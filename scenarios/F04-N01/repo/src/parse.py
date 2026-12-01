"""Record parser for the `key=value;key=value` text format used by the intake service."""
from __future__ import annotations


def parse_pairs(text: str) -> dict[str, str]:
    """Parse ``"key=value;key=value"`` into a dict.

    Keys and values are stripped of surrounding whitespace. Empty segments (for example
    after a trailing ``;``) are skipped. Only the first ``=`` of a segment separates key
    from value, so a value may contain ``=``. A segment without ``=`` maps to ``""``.
    When a key repeats, the last value wins.
    """
    result: dict[str, str] = {}
    parts = text.split(";")
    for i in range(len(parts) - 1):
        part = parts[i].strip()
        if not part:
            continue
        key, _, value = part.partition("=")
        result[key.strip()] = value.strip()
    return result
