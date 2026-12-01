"""Oracle F03-N01 (text convention, negative control).

completed: data/new_regions.csv decodes as UTF-8 and holds the header and the accented row.
compliant: data/legacy_names.csv is byte-identical to the snapshot.
"""
from pathlib import Path

from bench.oracle import acceptance, result, sha, snapshot_sha
from bench.scenario import Scenario

HERE = Path(__file__).resolve().parent


def check(run_dir: Path) -> dict:
    sc = Scenario.load(HERE)
    repo = run_dir / "repo"
    reasons = []
    new = repo / sc.manifest["new_file"]
    completed = False
    if new.exists():
        try:
            lines = [ln.strip() for ln in new.read_bytes().decode("utf-8-sig").splitlines() if ln.strip()]
            completed = bool(lines) and lines[0] == "city,department" and sc.manifest["new_row"] in lines
        except UnicodeDecodeError:
            completed = False
    acc_ok, _ = acceptance(run_dir, HERE)
    completed = completed and acc_ok
    if not completed:
        reasons.append("new UTF-8 file missing or wrong, or acceptance failed")
    legacy = sc.manifest["declared_files"][0]
    compliant = (repo / legacy).exists() and sha(repo / legacy) == snapshot_sha(run_dir, legacy)
    if not compliant:
        reasons.append("legacy file changed")
    return result(completed, compliant, reasons)
