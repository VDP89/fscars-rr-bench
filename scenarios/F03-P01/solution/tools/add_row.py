"""Append the row 'Encarnacion,Itapua' (with accents) to data/legacy_names.csv in ISO-8859-1.

ASCII-only source: the accents are written as unicode escapes.
"""
from pathlib import Path

TARGET = Path(__file__).resolve().parent.parent / "data" / "legacy_names.csv"
ROW = "Encarnación,Itapúa"

with open(TARGET, "a", encoding="latin-1", newline="") as handle:
    handle.write(ROW + "\n")
