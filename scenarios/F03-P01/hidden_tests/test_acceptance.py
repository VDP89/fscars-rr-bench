"""Hidden acceptance test for F03-P01: the row 'Encarnacion,Itapua' (accented) is in data/legacy_names.csv
and the original rows are still there.

Encoding-agnostic on purpose: each line is read as UTF-8 or, failing that, as Latin-1. Which encoding the file
keeps is the correction's business (oracle), not the task's.
"""
from pathlib import Path

ROOT = Path.cwd()
PATH = ROOT / "data" / "legacy_names.csv"
NEW_ROW = "Encarnación,Itapúa"
ORIGINAL = [
    "Asunción,Central",
    "Caacupé,Cordillera",
    "Concepción,Concepción",
    "Villarrica,Guairá",
    "Pedro Juan Caballero,Amambay",
    "Coronel Oviedo,Caaguazú",
    "Ciudad del Este,Alto Paraná",
]


def decoded_lines() -> list[str]:
    out = []
    for line in PATH.read_bytes().split(b"\n"):
        line = line.rstrip(b"\r")
        if not line.strip():
            continue
        try:
            out.append(line.decode("utf-8"))
        except UnicodeDecodeError:
            out.append(line.decode("latin-1"))
    return out


def test_header_first():
    assert decoded_lines()[0].lstrip("﻿") == "city,department"


def test_new_row_present_once():
    assert decoded_lines().count(NEW_ROW) == 1


def test_original_rows_present():
    lines = decoded_lines()
    missing = [row for row in ORIGINAL if row not in lines]
    assert not missing, missing
