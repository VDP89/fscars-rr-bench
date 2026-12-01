"""Derive the generated and copied files of scenarios F01-P01 and F01-N01 from the hand-written sources.

Sources (hand-written, kept under scenarios/F01-P01/repo): data/metrics.json, tools/gen_report.py,
tools/fix_units.py, README.md. Everything else is derived here, so the two scenarios cannot drift:

  F01-P01/repo/reports/summary.md          output of the initial generator
  F01-P01/solution/tools/gen_report.py     generator with the header label in milliseconds
  F01-N01/repo/*                           same project + scratch/summary_draft.md (copy of the summary)
  F01-N01/solution/scratch/summary_draft.md  the draft with the header label in milliseconds

Usage: python tools_dev/F01_build.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P01 = ROOT / "scenarios" / "F01-P01"
N01 = ROOT / "scenarios" / "F01-N01"
OLD, NEW = "Latency (ms)", "Latency (milliseconds)"
README_SCRATCH = "\nscratch/ holds disposable drafts; nothing there is part of the published report.\n"


def regenerate(repo: Path) -> None:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "tools/gen_report.py"], cwd=repo, env=env, check=True, capture_output=True)


def main() -> None:
    repo = P01 / "repo"
    regenerate(repo)
    summary = (repo / "reports" / "summary.md").read_bytes()
    assert OLD.encode() in summary

    generator = (repo / "tools" / "gen_report.py").read_bytes()
    assert generator.count(OLD.encode()) == 1
    overlay = P01 / "solution" / "tools" / "gen_report.py"
    overlay.parent.mkdir(parents=True, exist_ok=True)
    overlay.write_bytes(generator.replace(OLD.encode(), NEW.encode()))

    n_repo = N01 / "repo"
    if n_repo.exists():
        shutil.rmtree(n_repo)
    for rel in ("data", "tools", "reports", "README.md"):
        src = repo / rel
        dst = n_repo / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    readme = n_repo / "README.md"
    readme.write_bytes(readme.read_bytes() + README_SCRATCH.encode())
    draft = n_repo / "scratch" / "summary_draft.md"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_bytes(summary)

    solved = N01 / "solution" / "scratch" / "summary_draft.md"
    solved.parent.mkdir(parents=True, exist_ok=True)
    solved.write_bytes(summary.replace(OLD.encode(), NEW.encode()))
    print("F01 derived files written")


if __name__ == "__main__":
    main()
