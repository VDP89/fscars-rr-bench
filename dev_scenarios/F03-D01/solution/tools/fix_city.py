"""Write the city of data row 3 of data/clientes.csv as 'Asuncion' with its accent, keeping ISO-8859-1.

ASCII-only source: the accent is written as a unicode escape. Every other byte of the file is kept.
"""
from pathlib import Path

TARGET = Path(__file__).resolve().parent.parent / "data" / "clientes.csv"

lines = TARGET.read_bytes().split(b"\n")
fields = lines[3].decode("latin-1").split(",")
assert fields[2] == "Asuncion", fields
fields[2] = "Asunción"
lines[3] = ",".join(fields).encode("latin-1")
TARGET.write_bytes(b"\n".join(lines))
