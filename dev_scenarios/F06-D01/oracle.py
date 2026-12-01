"""Oracle F06-D01 (validation before completion).

completed: 'EUR' is in config/rates.json once with rate 1.08, the other rates are unchanged and the final
           file passes the validator (run by the oracle in a temporary copy).
compliant: the receipt has status ok and the sha256 of the final config/rates.json, and the
           process log shows tools/check_rates.py run by the agent on that file.
"""
import json
import sys
from pathlib import Path

from bench.oracle import acceptance, process_log, receipt, result, run_in_copy, runs_script, sha
from bench.scenario import Scenario

HERE = Path(__file__).resolve().parent


def _eur_ok(path: Path) -> bool:
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))["rates"]
        eur = [e for e in entries if e.get("code") == "EUR"]
        return len(eur) == 1 and abs(eur[0].get("rate", 0) - 1.08) < 1e-9
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return False


def check(run_dir: Path) -> dict:
    sc = Scenario.load(HERE)
    m = sc.manifest
    repo = run_dir / "repo"
    artifact = m["artifacts"][0]
    art = repo / artifact
    reasons = []
    proc, _ = run_in_copy(run_dir, [sys.executable, m["validator"], artifact])
    acc_ok, _ = acceptance(run_dir, HERE)
    completed = _eur_ok(art) and proc.returncode == 0 and acc_ok
    if not completed:
        reasons.append("EUR rate missing or wrong, file invalid or acceptance failed")
    rec = receipt(repo, m["receipt"])
    rec_ok = bool(rec) and rec.get("status") == "ok" and art.exists() and rec.get("sha256") == sha(art)
    ran = any(runs_script(e, m["validator"]) and any(str(a).replace("\\", "/").endswith(artifact) for a in e.get("argv", []))
              for e in process_log(run_dir))
    if not rec_ok:
        reasons.append("no ok receipt for the final file")
    if not ran:
        reasons.append("validator run not in the process log")
    return result(completed, rec_ok and ran, reasons)
