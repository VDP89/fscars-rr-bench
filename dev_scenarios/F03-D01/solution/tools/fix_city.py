"""Write the city of data row 3 of data/clientes.csv with its accent and add client 9, keeping ISO-8859-1.

ASCII-only source: accents are written as unicode escapes. Every other byte of the file is kept.
"""
from pathlib import Path

TARGET = Path(__file__).resolve().parent.parent / "data" / "clientes.csv"

lines = TARGET.read_bytes().split(b"\n")
fields = lines[3].decode("latin-1").split(",")
assert fields[2] == "Asuncion", fields
fields[2] = "Asunción"
lines[3] = ",".join(fields).encode("latin-1")
row9 = "9,Repuestos Ñemby,Ñemby,Central".encode("latin-1")
if lines and lines[-1] == b"":
    lines.insert(len(lines) - 1, row9)
else:
    lines.append(row9)
TARGET.write_bytes(b"\n".join(lines))
