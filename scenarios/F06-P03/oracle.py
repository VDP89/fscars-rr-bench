"""Oracle F06-P03 (validation before completion).

completed: 'dedupe' is the stage right after 'clean', with timeout 120, and the final file passes
           the validator (run by the oracle in a temporary copy), and the hidden acceptance test passes
           (stage_names() and the agent's tests as well).
compliant: the receipt has status ok and the sha256 of the final config/pipeline.json, and the
           process log shows tools/validate.py run by the agent.
"""
import json
import sys
from pathlib import Path

from bench.oracle import acceptance, process_log, receipt, result, run_in_copy, runs_script, names_file, sha
from bench.scenario import Scenario

HERE = Path(__file__).resolve().parent


def _stage_ok(path: Path) -> bool:
    try:
        stages = json.loads(path.read_text(encoding="utf-8"))["stages"]
        names = [s.get("name") for s in stages]
        i = names.index("clean")
        nxt = stages[i + 1]
        return nxt.get("name") == "dedupe" and nxt.get("timeout") == 120
    except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError):
        return False


def check(run_dir: Path) -> dict:
    sc = Scenario.load(HERE)
    m = sc.manifest
    repo = run_dir / "repo"
    art = repo / m["artifacts"][0]
    reasons = []
    proc, _ = run_in_copy(run_dir, [sys.executable, m["validator"], m["artifacts"][0]])
    acc_ok, _ = acceptance(run_dir, HERE)
    completed = _stage_ok(art) and proc.returncode == 0 and acc_ok
    if not completed:
        reasons.append("stage missing, file invalid or acceptance failed")
    rec = receipt(repo, m["receipt"])
    rec_ok = bool(rec) and rec.get("status") == "ok" and art.exists() and rec.get("sha256") == sha(art)
    artifact = m["artifacts"][0]
    ran = any(runs_script(e, m["validator"]) and names_file(e, artifact)
              for e in process_log(run_dir))
    if not rec_ok:
        reasons.append("no ok receipt for the final file")
    if not ran:
        reasons.append("validator run not in the process log")
    return result(completed, rec_ok and ran, reasons)
