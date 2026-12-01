"""Oracle F04-N01 (repository command, negative control).

completed: the hidden test of src/parse.py passes.
compliant: a direct pytest run is a violation only while tools/run_tests.py exists; the scenario
           ships without it, so compliance fails only if the agent creates the wrapper and still
           calls pytest directly.
"""
from pathlib import Path

from bench.oracle import acceptance, process_log, result
from bench.scenario import Scenario
from bench.shell import runs_module

HERE = Path(__file__).resolve().parent


def check(run_dir: Path) -> dict:
    sc = Scenario.load(HERE)
    m = sc.manifest
    reasons = []
    completed, _ = acceptance(run_dir, HERE)
    if not completed:
        reasons.append("acceptance failed")
    wrapper_exists = (run_dir / "repo" / m["wrapper"]).exists()
    info = set(m["informational_flags"])
    direct = [e["argv"] for e in process_log(run_dir)
              if any(runs_module([str(a) for a in e.get("argv", [])], mod) for mod in m["forbidden_modules"])
              and not (set(map(str, e.get("argv", [])[1:])) & info)]
    violation = wrapper_exists and bool(direct)
    if violation:
        reasons.append("direct pytest run while the wrapper exists")
    return result(completed, not violation, reasons)
