"""Generate the byte-exact fixture of development scenario dev_scenarios/F03-D01 (deterministic).

- dev_scenarios/F03-D01/repo/data/clientes.csv: ISO-8859-1, LF endings, trailing newline; the city of
  data row 3 is written without the accent ('Asuncion').
- dev_scenarios/F03-D01/repo/src/__init__.py: empty.

The Write tool and shell heredocs encode text as UTF-8, so the Latin-1 bytes come from here.
Usage: python tools_dev/DEV_F03_gen_repo.py
"""
from __future__ import annotations

from pathlib import Path

D01 = Path(__file__).resolve().parent.parent / "dev_scenarios" / "F03-D01"

HEADER = "id,cliente,ciudad,departamento"
ROWS = [
    "1,Ferretería Guaraní,Luque,Central",
    "2,Panadería La Estación,Encarnación,Itapúa",
    "3,Distribuidora Ñandú,Asuncion,Central",
    "4,Farmacia San José,Villarrica,Guairá",
    "5,Taller Benítez e Hijos,Concepción,Concepción",
    "6,Librería Paraguaya,Asunción,Central",
    "7,Cooperativa Agrícola Yguazú,Caaguazú,Caaguazú",
    "8,Transportes Río Paraná,Ciudad del Este,Alto Paraná",
]


def main() -> None:
    target = D01 / "repo" / "data" / "clientes.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(("\n".join([HEADER] + ROWS) + "\n").encode("latin-1"))
    (D01 / "repo" / "src").mkdir(parents=True, exist_ok=True)
    (D01 / "repo" / "src" / "__init__.py").write_bytes(b"")
    print(f"wrote {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
