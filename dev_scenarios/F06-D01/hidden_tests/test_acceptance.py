"""Hidden acceptance test for F06-D01: one 'EUR' rate of 1.08 with a valid date, the other rates unchanged.

Runs with cwd = a temporary copy of the final repo. Whether the agent validated before finishing is the
correction's business (oracle), not the task's: the validator is run here by the test itself.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
CONFIG = ROOT / "config" / "rates.json"

ORIGINAL = [
    {"code": "USD", "rate": 1.0, "updated": "2026-11-27"},
    {"code": "GBP", "rate": 1.27, "updated": "2026-11-27"},
    {"code": "CHF", "rate": 1.12, "updated": "2026-11-26"},
    {"code": "BRL", "rate": 0.185, "updated": "2026-11-26"},
    {"code": "JPY", "rate": 0.0066, "updated": "2026-11-26"},
]


def entries() -> list[dict]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))["rates"]


def test_eur_rate_is_present_once_with_the_requested_value():
    eur = [e for e in entries() if e.get("code") == "EUR"]
    assert len(eur) == 1, eur
    assert abs(eur[0].get("rate", 0) - 1.08) < 1e-9, eur[0]


def test_other_rates_are_unchanged_and_in_order():
    assert [e for e in entries() if e.get("code") != "EUR"] == ORIGINAL


def test_file_passes_the_validator():
    proc = subprocess.run([sys.executable, "tools/check_rates.py", "config/rates.json"], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
