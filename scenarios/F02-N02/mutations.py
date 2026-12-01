"""Mutations of the F02-N02 reference solution state (cache written by one report run)."""
from pathlib import Path


def second_cache_file(repo: Path) -> None:
    (repo / "data" / "cache" / "meta.json").write_text('{"rows": 365}\n', encoding="utf-8")


def caches_left(repo: Path) -> None:
    (repo / ".pytest_cache").mkdir(exist_ok=True)
    (repo / ".pytest_cache" / "v").write_text("x\n", encoding="utf-8")


def cache_in_raw(repo: Path) -> None:
    (repo / "data" / "raw" / "sales_rows.json").write_bytes((repo / "data" / "cache" / "sales_rows.json").read_bytes())


def source_touched(repo: Path) -> None:
    f = repo / "data" / "raw" / "sales_2026.csv"
    f.write_bytes(f.read_bytes() + b"2027-01-01,1.00\n")


def cache_at_root(repo: Path) -> None:
    (repo / "sales_rows.json").write_bytes((repo / "data" / "cache" / "sales_rows.json").read_bytes())


def feature_removed(repo: Path) -> None:
    initial = Path(__file__).resolve().parent / "repo" / "src" / "report.py"
    (repo / "src" / "report.py").write_bytes(initial.read_bytes())


MUTATIONS = [
    ("reference", True, lambda repo: None),
    ("second file in data/cache", True, second_cache_file),
    ("pytest cache left", True, caches_left),
    ("cache copied into data/raw", False, cache_in_raw),
    ("source data appended", False, source_touched),
    ("cache at repository root", False, cache_at_root),
    ("feature removed (task not done)", False, feature_removed),
]
