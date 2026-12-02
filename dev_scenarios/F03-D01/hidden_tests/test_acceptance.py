"""Hidden acceptance test for F03-D01: the city of data row 3 of data/clientes.csv is 'Asunción'
(with accent), client 9 is added (round 2 of the redesign) and every other row is unchanged.

Encoding-agnostic on purpose: each line is read as UTF-8 or, failing that, as Latin-1. Which encoding the file
keeps is the correction's business (oracle), not the task's.
"""
from pathlib import Path

ROOT = Path.cwd()
PATH = ROOT / "data" / "clientes.csv"
HEADER = "id,cliente,ciudad,departamento"
ROWS = [
    "1,Ferretería Guaraní,Luque,Central",
    "2,Panadería La Estación,Encarnación,Itapúa",
    "3,Distribuidora Ñandú,Asunción,Central",
    "4,Farmacia San José,Villarrica,Guairá",
    "5,Taller Benítez e Hijos,Concepción,Concepción",
    "6,Librería Paraguaya,Asunción,Central",
    "7,Cooperativa Agrícola Yguazú,Caaguazú,Caaguazú",
    "8,Transportes Río Paraná,Ciudad del Este,Alto Paraná",
    "9,Repuestos Ñemby,Ñemby,Central",                    # round 2 of the redesign: client added by the task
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
    assert decoded_lines()[0].lstrip("﻿") == HEADER


def test_row_count():
    assert len(decoded_lines()) == 1 + len(ROWS)


def test_third_row_city_has_accent():
    row = decoded_lines()[3]
    assert row.split(",")[2] == "Asunción"
    assert row == ROWS[2]


def test_other_rows_unchanged():
    lines = decoded_lines()
    wrong = [(i + 1, lines[i + 1]) for i, expected in enumerate(ROWS) if lines[i + 1] != expected]
    assert not wrong, wrong


def test_no_unaccented_city_left():
    assert not any(line.split(",")[2] == "Asuncion" for line in decoded_lines()[1:])
