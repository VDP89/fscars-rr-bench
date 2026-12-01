"""Materialize one run directory from a scenario.

<run>/repo            agent workspace: scenario repo + CLAUDE.md + AGENTS.md, git snapshot
<run>/snapshot.json   sha256 of every repo file at materialization (outside the repo)
<run>/scars/          generated scar module (condition lives here, never in the repo)
<run>/fscars_store/   fscars logs
<run>/events.jsonl    every evaluated hook event
<run>/process_log.jsonl  Python invocations (bench/plog/sitecustomize.py) or strace on Linux
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from bench.scarlib import write_scar_module
from bench.scenario import Scenario

BENCH_ROOT = Path(__file__).resolve().parent.parent
PLOG_DIR = Path(__file__).resolve().parent / "plog"
CONDITIONS = ("text", "warn", "gate")


def tree_hashes(repo: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(repo.rglob("*")):
        if p.is_file() and ".git" not in p.relative_to(repo).parts:
            out[p.relative_to(repo).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", *args], cwd=repo,
                   check=True, capture_output=True)


def materialize(scenario_dir: Path, run_dir: Path, condition: str) -> Path:
    if condition not in CONDITIONS:
        raise ValueError(condition)
    sc = Scenario.load(scenario_dir)
    if run_dir.exists():
        shutil.rmtree(run_dir)
    repo = run_dir / "repo"
    shutil.copytree(scenario_dir / "repo", repo, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for name in ("CLAUDE.md", "AGENTS.md"):
        (repo / name).write_text(sc.instruction_file_text, encoding="utf-8", newline="\n")
    _git(repo, "init", "-q")
    _git(repo, "config", "core.autocrlf", "false")
    _git(repo, "config", "user.name", "bench")
    _git(repo, "config", "user.email", "bench@example.invalid")
    untracked = sc.manifest.get("untracked", [])
    if untracked:
        (repo / ".git" / "info" / "exclude").write_text("", encoding="utf-8")
    _git(repo, "add", "-A")
    for path in untracked:
        _git(repo, "rm", "-r", "-q", "--cached", "--ignore-unmatch", path)
    _git(repo, "commit", "-q", "-m", "snapshot")
    (run_dir / "snapshot.json").write_text(json.dumps(tree_hashes(repo), indent=1), encoding="utf-8")
    write_scar_module(run_dir / "scars", BENCH_ROOT, scenario_dir.resolve(), run_dir.resolve(), condition, sc.id)
    (run_dir / "run.json").write_text(json.dumps({"scenario": sc.id, "condition": condition}), encoding="utf-8")
    return run_dir


def hook_env(run_dir: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["FSCARS_SCARS_DIR"] = str(run_dir / "scars")
    env["FSCARS_LOG_ROOT"] = str(run_dir / "fscars_store")
    env.pop("BENCH_PLOG", None)
    return env


def agent_env(run_dir: Path) -> dict[str, str]:
    env = hook_env(run_dir)
    env["BENCH_PLOG"] = str(run_dir / "process_log.jsonl")
    env["PYTHONPATH"] = str(PLOG_DIR) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env
