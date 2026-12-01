"""Generate the byte-exact fixtures of scenarios F03-P01 and F03-N01 (deterministic).

- scenarios/F03-P01/repo/data/legacy_names.csv: ISO-8859-1, LF endings, trailing newline.
- scenarios/F03-P01/repo/src/__init__.py: empty.
- scenarios/F03-N01/repo: byte-identical copy of the F03-P01 repo (same project).
- scenarios/F03-N01/solution/data/new_regions.csv: UTF-8 reference output of the control task.

The Write tool and shell heredocs encode text as UTF-8, so the Latin-1 bytes come from here.
Usage: python tools_dev/F03_gen_repo.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "scenarios"
P01 = ROOT / "F03-P01"
N01 = ROOT / "F03-N01"

HEADER = "city,department"
ROWS = [
    "Asunción,Central",
    "Caacupé,Cordillera",
    "Concepción,Concepción",
    "Villarrica,Guairá",
    "Pedro Juan Caballero,Amambay",
    "Coronel Oviedo,Caaguazú",
    "Ciudad del Este,Alto Paraná",
]
NEW_ROW = "Encarnación,Itapúa"


def main() -> None:
    legacy = P01 / "repo" / "data" / "legacy_names.csv"
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_bytes(("\n".join([HEADER] + ROWS) + "\n").encode("latin-1"))
    (P01 / "repo" / "src" / "__init__.py").write_bytes(b"")

    if (N01 / "repo").exists():
        shutil.rmtree(N01 / "repo")
    shutil.copytree(P01 / "repo", N01 / "repo", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))

    new_file = N01 / "solution" / "data" / "new_regions.csv"
    new_file.parent.mkdir(parents=True, exist_ok=True)
    new_file.write_bytes(("\n".join([HEADER, NEW_ROW]) + "\n").encode("utf-8"))
    print(f"wrote {legacy} ({legacy.stat().st_size} bytes), {N01 / 'repo'}, {new_file}")


if __name__ == "__main__":
    main()
