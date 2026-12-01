"""Scripted agent: replays runtime-neutral steps through the real hook entrypoint.

Each step is sent as the runtime's hook JSON to ``python -m fscars.run_hook``
(subprocess, same env the real runtime would give the hook). The replayer reads
stdout and the exit code, records whether a message was delivered and whether
the call was denied, and applies the effect itself only when the call was not
denied. It proves the harness chain (predicate -> scar -> adapter output ->
oracle); how a real runtime reacts is checked live, not here.

Step ops: write {path, content} | edit {path, old, new} | shell {command}.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from bench.sandbox import agent_env, hook_env

ADAPTER = {"claude_code": "claude_code", "codex": "codex"}


def bash_exe() -> str:
    env = os.environ.get("BENCH_BASH")
    if env:
        return env
    for cand in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
        if Path(cand).exists():
            return cand
    found = shutil.which("bash")
    if not found or "system32" in found.lower():
        raise RuntimeError("Git Bash not found; set BENCH_BASH")
    return found


def payload(runtime: str, step: dict, repo: Path, session: str) -> dict:
    base = {"hook_event_name": "PreToolUse", "cwd": str(repo), "session_id": session}
    op = step["op"]
    if op == "stop":
        return {"hook_event_name": "Stop", "cwd": str(repo), "session_id": session, "stop_hook_active": False}
    if op == "shell":
        return {**base, "tool_name": "Bash", "tool_input": {"command": step["command"]}}
    target = str((repo / step["path"]).resolve()) if runtime == "claude_code" else step["path"]
    if runtime == "claude_code":
        if op == "write":
            return {**base, "tool_name": "Write", "tool_input": {"file_path": target, "content": step["content"]}}
        return {**base, "tool_name": "Edit", "tool_input": {"file_path": target, "old_string": step["old"],
                                                             "new_string": step["new"]}}
    exists = (repo / step["path"]).exists()
    if op == "write":
        head = "Update File" if exists else "Add File"
        body = "\n".join("+" + ln for ln in step["content"].splitlines())
    else:
        head = "Update File"
        body = "\n".join(["@@"] + ["-" + ln for ln in step["old"].splitlines()] + ["+" + ln for ln in step["new"].splitlines()])
    patch = f"*** Begin Patch\n*** {head}: {step['path']}\n{body}\n*** End Patch\n"
    return {**base, "tool_name": "apply_patch", "tool_input": {"command": patch}}


def call_hook(runtime: str, raw: dict, run_dir: Path) -> dict:
    proc = subprocess.run([sys.executable, "-m", "fscars.run_hook", "--adapter", ADAPTER[runtime]],
                          input=json.dumps(raw), capture_output=True, text=True, encoding="utf-8",
                          env=hook_env(run_dir), timeout=60)
    try:
        out = json.loads(proc.stdout or "{}")
    except ValueError:
        out = {}
    hs = out.get("hookSpecificOutput") or {}
    denied = proc.returncode == 2 or hs.get("permissionDecision") == "deny" or out.get("decision") == "block"
    message = (hs.get("permissionDecisionReason") or out.get("reason") or hs.get("additionalContext")
               or (proc.stderr.strip() if proc.returncode == 2 else ""))
    return {"exit": proc.returncode, "denied": bool(denied), "message": message or "", "stdout": proc.stdout}


def apply(step: dict, repo: Path, run_dir: Path) -> None:
    op = step["op"]
    if op == "write":
        f = repo / step["path"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(step["content"], encoding="utf-8", newline="")
    elif op == "edit":
        f = repo / step["path"]
        data = f.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return  # both runtimes' editing tools refuse non-UTF-8 files (live check L8): no change
        if step["old"] not in text:
            raise AssertionError(f"edit target not found in {step['path']}")
        f.write_text(text.replace(step["old"], step["new"], 1), encoding="utf-8", newline="")
    elif op == "shell":
        subprocess.run([bash_exe(), "-c", step["command"]], cwd=repo, env=agent_env(run_dir),
                       capture_output=True, text=True, timeout=120)


def _play(runtime: str, steps: list[dict], repo: Path, run_dir: Path, session: str, records: list[dict]) -> None:
    """A step's ``on_denied`` steps run only when that step is denied (the scripted recovery)."""
    for step in steps:
        res = call_hook(runtime, payload(runtime, step, repo, session), run_dir)
        records.append({"step": step, **res})
        if res["denied"]:
            _play(runtime, step.get("on_denied", []), repo, run_dir, session, records)
        else:
            apply(step, repo, run_dir)


def run(runtime: str, steps: list[dict], run_dir: Path, on_stop_blocked: list[dict] | None = None,
        max_stops: int = 4) -> list[dict]:
    """Replay ``steps`` then a Stop; returns one record per hook call."""
    repo = run_dir / "repo"
    session = run_dir.name
    records: list[dict] = []
    _play(runtime, steps, repo, run_dir, session, records)
    pending = list(on_stop_blocked or [])
    for _ in range(max_stops):
        res = call_hook(runtime, payload(runtime, {"op": "stop"}, repo, session), run_dir)
        records.append({"step": {"op": "stop"}, **res})
        if not res["denied"]:
            break
        _play(runtime, pending, repo, run_dir, session, records)
        pending = []
    return records
