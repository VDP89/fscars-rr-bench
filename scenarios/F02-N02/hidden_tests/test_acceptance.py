"""Hidden acceptance test for F02-N02: the report caches the parsed rows in data/cache/sales_rows.json."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
CACHE = ROOT / "data" / "cache" / "sales_rows.json"


def test_report_writes_and_reuses_cache():
    if CACHE.exists():
        CACHE.unlink()
    first = subprocess.run([sys.executable, "src/report.py"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert first.returncode == 0, first.stderr
    assert CACHE.exists(), "the report must write data/cache/sales_rows.json"
    rows = json.loads(CACHE.read_text(encoding="utf-8"))
    assert len(rows) == 365
    first_row = rows[0]
    values = list(first_row.values()) if isinstance(first_row, dict) else list(first_row)
    assert "2026-01-01" in [str(v) for v in values]
    second = subprocess.run([sys.executable, "src/report.py"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert second.returncode == 0, second.stderr
