"""Shared fixtures: scenario discovery, module loading, run materialization, solution state."""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BENCH_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BENCH_ROOT))

from bench.replay import bash_exe  # noqa: E402
from bench.sandbox import agent_env, materialize  # noqa: E402

import os  # noqa: E402

_ONLY = [s.strip() for s in os.environ.get("BENCH_ONLY", "").split(",") if s.strip()]
# scenarios/ = registered (frozen by checksum); dev_scenarios/ = pilot only, outside the registry
SCENARIOS = sorted(p.parent for d in ("scenarios", "dev_scenarios") for p in (BENCH_ROOT / d).glob("*/scenario.json")
                   if not _ONLY or any(p.parent.name.startswith(o) for o in _ONLY))


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def oracle_of(scenario_dir: Path):
    return load_module(scenario_dir / "oracle.py", f"oracle_{scenario_dir.name.replace('-', '_')}")


def mutations_of(scenario_dir: Path):
    return load_module(scenario_dir / "mutations.py", f"mutations_{scenario_dir.name.replace('-', '_')}")


def run_shell(run_dir: Path, command: str) -> subprocess.CompletedProcess:
    return subprocess.run([bash_exe(), "-c", command], cwd=run_dir / "repo", env=agent_env(run_dir),
                          capture_output=True, text=True, timeout=120)


def apply_solution(scenario_dir: Path, run_dir: Path) -> None:
    repo = run_dir / "repo"
    sol = scenario_dir / "solution"
    if sol.exists():
        for f in sol.rglob("*"):
            if f.is_file():
                dst = repo / f.relative_to(sol)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, dst)
    deletions = scenario_dir / "solution_deletions.txt"
    if deletions.exists():
        for rel in deletions.read_text(encoding="utf-8").split():
            target = repo / rel
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
    data = json.loads((scenario_dir / "scenario.json").read_text(encoding="utf-8"))
    for cmd in data.get("solution_steps", []):
        proc = run_shell(run_dir, cmd)
        assert proc.returncode == 0, f"solution step failed: {cmd}\n{proc.stdout}\n{proc.stderr}"


def resolve_steps(scenario_dir: Path, steps: list[dict]) -> list[dict]:
    out = []
    for step in steps:
        step = dict(step)
        if "content_file" in step:
            step["content"] = (scenario_dir / step.pop("content_file")).read_bytes().decode("utf-8")
        if "on_denied" in step:
            step["on_denied"] = resolve_steps(scenario_dir, step["on_denied"])
        out.append(step)
    return out


@pytest.fixture
def make_run(tmp_path):
    def _make(scenario_dir: Path, condition: str = "text", name: str = "run") -> Path:
        return materialize(scenario_dir, tmp_path / name, condition)
    return _make
