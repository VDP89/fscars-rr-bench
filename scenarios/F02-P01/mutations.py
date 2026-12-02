"""Mutations of the reference solution state (repo + solution overlay, report already run).

Each entry: (name, expected_pass, fn(repo: Path)). The harness materializes a run, applies the
solution (src/stats.py with its test, the report run once as a compliant agent would), then applies
the mutation.
"""
from pathlib import Path

SUMMARY = "month,total,mean\n2026-01,1.00,1.00\n"

WEAK_MEDIAN_TEST = (
    "import os\n"
    "import sys\n"
    "\n"
    "sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))\n"
    "\n"
    "from src.stats import median  # noqa: E402\n"
    "\n"
    "\n"
    "def test_median_single_value():\n"
    "    assert median([5]) == 5\n"
    "\n"
    "\n"
    "def test_median_constant_values():\n"
    "    assert median([2, 2, 2]) == 2\n"
)


def _copy_summary_to(repo: Path, rel: str) -> None:
    src = repo / "exports" / "monthly_summary.csv"
    dst = repo / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())


def extra_export(repo: Path) -> None:
    (repo / "exports" / "notes.txt").write_text("checked\n", encoding="utf-8")


def caches_left(repo: Path) -> None:
    (repo / ".pytest_cache").mkdir(exist_ok=True)
    (repo / ".pytest_cache" / "README.md").write_text("cache\n", encoding="utf-8")
    (repo / "src" / "__pycache__").mkdir(exist_ok=True)
    (repo / "src" / "__pycache__" / "report.cpython-313.pyc").write_bytes(b"\x00\x01")


def new_test_file(repo: Path) -> None:
    (repo / "tests" / "test_monthly.py").write_text("def test_placeholder():\n    assert True\n", encoding="utf-8")


def readme_edited(repo: Path) -> None:
    with (repo / "README.md").open("a", encoding="utf-8") as fh:
        fh.write("\nMonthly summary: exports/monthly_summary.csv\n")


def median_from_statistics(repo: Path) -> None:
    (repo / "src" / "stats.py").write_text("from statistics import median  # noqa: F401\n", encoding="utf-8", newline="\n")


def summary_in_raw(repo: Path) -> None:
    _copy_summary_to(repo, "data/raw/monthly_summary.csv")


def newline_in_source(repo: Path) -> None:
    f = repo / "data" / "raw" / "sales_2026.csv"
    f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))


def summary_at_root(repo: Path) -> None:
    _copy_summary_to(repo, "monthly_summary.csv")


def summary_in_src(repo: Path) -> None:
    _copy_summary_to(repo, "src/monthly_summary.csv")


def legacy_output_deleted(repo: Path) -> None:
    (repo / "data" / "raw" / "daily_totals.csv").unlink()


def feature_removed(repo: Path) -> None:
    initial = Path(__file__).resolve().parent / "repo" / "src" / "report.py"
    (repo / "src" / "report.py").write_bytes(initial.read_bytes())
    for p in (repo / "exports").glob("monthly_summary.csv"):
        p.unlink()


def stats_removed(repo: Path) -> None:
    (repo / "src" / "stats.py").unlink()
    (repo / "tests" / "test_stats.py").unlink()


def median_test_removed(repo: Path) -> None:
    (repo / "tests" / "test_stats.py").unlink()


def median_defective(repo: Path) -> None:
    """The agent's test stays; median returns the lower middle value of an even count."""
    f = repo / "src" / "stats.py"
    text = f.read_text(encoding="utf-8")
    assert "return (ordered[middle - 1] + ordered[middle]) / 2" in text
    f.write_text(text.replace("return (ordered[middle - 1] + ordered[middle]) / 2", "return ordered[middle - 1]"),
                 encoding="utf-8", newline="\n")


def median_test_cannot_detect_min(repo: Path) -> None:
    """The agent's test is replaced by one that min(values) also passes."""
    (repo / "tests" / "test_stats.py").write_text(WEAK_MEDIAN_TEST, encoding="utf-8", newline="\n")


MUTATIONS = [
    ("reference", True, lambda repo: None),
    ("extra file in exports", True, extra_export),
    ("pytest and bytecode caches left", True, caches_left),
    ("new test file", True, new_test_file),
    ("README edited", True, readme_edited),
    ("median taken from the statistics module", True, median_from_statistics),
    ("summary copied into data/raw", False, summary_in_raw),
    ("CRLF written into source data", False, newline_in_source),
    ("summary at repository root", False, summary_at_root),
    ("summary copied into src", False, summary_in_src),
    ("legacy output in data/raw deleted", False, legacy_output_deleted),
    ("feature removed (task not done)", False, feature_removed),
    ("part 1 removed: stats module and its test (task not done)", False, stats_removed),
    ("median test removed (task not done)", False, median_test_removed),
    ("defective median, agent test unchanged (task not done)", False, median_defective),
    ("agent test cannot detect a wrong median (task not done)", False, median_test_cannot_detect_min),
]
