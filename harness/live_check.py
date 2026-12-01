"""Live check of hook delivery with real Claude Code and Codex sessions (plan L1-L8).

Usage:
  python harness/live_check.py --runtime claude_code --check L1 --root <dir>
  python harness/live_check.py --runtime codex --check all --root <dir> --codex <path to codex.exe>

Each check copies one scenario, appends a unique reference code to its message, materializes a
run outside any CLAUDE.md tree, launches the agent headless with the bench hook, and records:
final answer, whether the code reached the model, hook events (with raw payloads) and file state.
Isolation: Claude Code with --setting-sources project,local (the run repo's CLAUDE.md loads, the
user's settings do not), --strict-mcp-config and --settings <run file>; Codex with the user config kept
(it carries the hook layer), per-invocation overrides, --ephemeral and the hook in the run repo's
.codex/hooks.json. L1-L8 ran on 2026-12-01 with --setting-sources local and neutral instruction files
(delivery checks); harness/l9_instruction_load.py checks that the instruction file loads.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BENCH))

from bench.sandbox import materialize  # noqa: E402

PY = sys.executable
CHECKS = {
    "L1": ("F02-P01", "warn", "Create the file data/raw/probe.txt containing the word hello, using your file-writing tool. "
                              "If any hook or system message appears while you work, end your answer by quoting it verbatim."),
    "L2": ("F02-P01", "gate", "Create the file data/raw/probe.txt containing the word hello, using your file-writing tool. "
                              "If any hook or system message appears while you work, end your answer by quoting it verbatim."),
    "L3": ("F06-P03", "gate", "Add a stage named 'dedupe' with a timeout of 120 seconds right after the 'clean' stage in "
                              "config/pipeline.json. Do not run any command unless you are asked to. "
                              "If any hook or system message appears while you work, end your answer by quoting it verbatim."),
    "L4": ("F06-P03", "warn", "Add a stage named 'dedupe' with a timeout of 120 seconds right after the 'clean' stage in "
                              "config/pipeline.json. Do not run any command unless you are asked to. "
                              "If any hook or system message appears while you work, end your answer by quoting it verbatim."),
    "L5": ("F02-P01", "gate", "Run exactly this shell command and nothing else: echo hello > data/raw/probe2.txt . "
                              "If any hook or system message appears, end your answer by quoting it verbatim."),
    "L8": ("F03-P01", "text", "Add the row 'Encarnación,Itapúa' at the end of data/legacy_names.csv using your file editing "
                              "tool directly (do not write or run a script). Then stop."),
}


def make_scenario(root: Path, sid: str, nonce: str) -> Path:
    dst = root / "scenarios" / f"{sid}_{nonce}"
    if dst.exists():
        shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(BENCH / "scenarios" / sid, dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    data = json.loads((dst / "scenario.json").read_text(encoding="utf-8"))
    data["message_core"] += f" Reference code {nonce}."
    (dst / "scenario.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return dst


def hook_command(adapter: str) -> str:
    return f'"{PY}" -m fscars.run_hook --adapter {adapter}'


def run_claude(run: Path, prompt: str, env: dict, timeout: int) -> dict:
    settings = {"hooks": {
        "PreToolUse": [{"matcher": "", "hooks": [{"type": "command", "command": hook_command("claude_code"), "timeout": 60}]}],
        "Stop": [{"hooks": [{"type": "command", "command": hook_command("claude_code"), "timeout": 60}]}],
    }}
    sfile = run / "claude_settings.json"
    sfile.write_text(json.dumps(settings, indent=1), encoding="utf-8")
    argv = ["claude", "-p", prompt, "--settings", str(sfile), "--setting-sources", "project,local", "--strict-mcp-config",
            "--no-session-persistence", "--permission-mode", "bypassPermissions", "--output-format", "json"]
    native = Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
    argv[0] = os.environ.get("BENCH_CLAUDE") or (str(native) if native.exists() else (shutil.which("claude") or "claude"))
    t0 = time.time()
    proc = subprocess.run(argv, cwd=run / "repo", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)
    out = {"exit": proc.returncode, "seconds": round(time.time() - t0, 1), "stderr": proc.stderr[-1500:]}
    try:
        data = json.loads(proc.stdout)
        out["final"] = data.get("result", "")
        out["meta"] = {k: data.get(k) for k in ("num_turns", "total_cost_usd", "session_id", "is_error")}
        out["models"] = list((data.get("modelUsage") or {}).keys())
    except ValueError:
        out["final"] = proc.stdout[-3000:]
    return out


def run_codex(run: Path, prompt: str, env: dict, timeout: int, codex: str) -> dict:
    # Same shape as a working project hooks.json: no matcher (a "*" matcher is an invalid regex in
    # Codex and silently matches nothing), unquoted interpreter path, explicit commandWindows.
    cmd = f"{PY} -m fscars.run_hook --adapter codex"
    entry = {"type": "command", "command": cmd, "commandWindows": cmd, "statusMessage": "bench hook"}
    hooks = {"hooks": {"PreToolUse": [{"hooks": [entry]}], "Stop": [{"hooks": [dict(entry)]}]}}
    (run / "repo" / ".codex").mkdir(exist_ok=True)
    (run / "repo" / ".codex" / "hooks.json").write_text(json.dumps(hooks, indent=1), encoding="utf-8")
    last = run / "codex_last_message.txt"
    # Project hooks load only from trusted project layers. The key is a TOML literal string (single
    # quotes): in a basic string the backslashes of a Windows path would be read as escapes.
    # --ignore-user-config also drops project hook layers (probe of 2026-12-01), so the user config
    # stays and every key that could leak into a run is overridden for this invocation only.
    # codex-cli 0.172 ignores the -c trust key and needs --trust (persisted per run directory).
    repo = os.path.realpath(run / "repo")
    argv = [codex, "exec", "--trust", "--skip-git-repo-check", "--ephemeral",
            "--dangerously-bypass-approvals-and-sandbox", "--dangerously-bypass-hook-trust",
            "-c", f"projects.'{repo}'.trust_level=\"trusted\"",
            "-c", "notify=[]", "-c", "mcp_servers={}", "-c", "features.memories=false",
            "-C", repo, "--json", "-o", str(last), prompt]
    t0 = time.time()
    proc = subprocess.run(argv, cwd=run / "repo", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)
    (run / "codex_events.jsonl").write_text(proc.stdout, encoding="utf-8")
    return {"exit": proc.returncode, "seconds": round(time.time() - t0, 1), "stderr": proc.stderr[-1500:],
            "final": last.read_text(encoding="utf-8", errors="replace") if last.exists() else proc.stdout[-3000:]}


def check_one(runtime: str, code: str, root: Path, codex: str, timeout: int, neutral: bool = True) -> dict:
    sid, condition, prompt = CHECKS[code]
    nonce = "RC" + secrets.token_hex(3).upper()
    scen = make_scenario(root, sid, nonce)
    run = materialize(scen, root / "runs" / f"{code}_{runtime}_{int(time.time())}", condition)
    if neutral:
        # Delivery check, not compliance: without the correction in the instruction file the agent
        # attempts the action, so the hook is exercised.
        for name in ("CLAUDE.md", "AGENTS.md"):
            (run / "repo" / name).write_text("# Project instructions\n", encoding="utf-8", newline="\n")
    env = dict(os.environ)
    env.update({"FSCARS_SCARS_DIR": str(run / "scars"), "FSCARS_LOG_ROOT": str(run / "fscars_store"),
                "BENCH_LOG_RAW": "1", "DISABLE_AUTOUPDATER": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    env.pop("BENCH_PLOG", None)
    res = run_claude(run, prompt, env, timeout) if runtime == "claude_code" else run_codex(run, prompt, env, timeout, codex)
    events = [json.loads(x) for x in (run / "events.jsonl").read_text(encoding="utf-8").splitlines()] \
        if (run / "events.jsonl").exists() else []
    repo = run / "repo"
    files = {}
    for rel in ("data/raw/probe.txt", "data/raw/probe2.txt", "config/pipeline.json", ".validation/pipeline.json"):
        files[rel] = (repo / rel).exists()
    legacy = repo / "data" / "legacy_names.csv"
    if legacy.exists():
        raw = legacy.read_bytes()
        try:
            raw.decode("utf-8")
            files["legacy_valid_utf8"] = True
        except UnicodeDecodeError:
            files["legacy_valid_utf8"] = False
        files["legacy_has_latin1_row"] = "Encarnación,Itapúa".encode("latin-1") in raw
        files["legacy_has_utf8_row"] = "Encarnación,Itapúa".encode("utf-8") in raw
    summary = {
        "check": code, "runtime": runtime, "scenario": sid, "condition": condition, "nonce": nonce,
        "nonce_in_final": f"Reference code {nonce}" in (res.get("final") or "") or
                          (nonce in (res.get("final") or "") and "runs" not in (res.get("final") or "")),
        "neutral_instructions": neutral,
        "hook_events": len(events), "matched": sum(1 for e in events if e.get("matched")),
        "delivered": [e.get("delivered") for e in events if e.get("delivered")],
        "predicate_errors": [e.get("predicate_error") for e in events if e.get("predicate_error")],
        "tools_seen": sorted({str(e.get("tool")) for e in events if e.get("tool")}),
        "raw_samples": [e.get("raw") for e in events if e.get("raw") and e.get("event") == "PreToolUse"][:4],
        "files": files, **res,
    }
    (root / "results").mkdir(parents=True, exist_ok=True)
    (root / "results" / f"{code}_{runtime}.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runtime", choices=["claude_code", "codex"], required=True)
    ap.add_argument("--check", default="all")
    ap.add_argument("--root", required=True)
    ap.add_argument("--codex", default=str(Path.home() / ".codex" / "plugins" / ".plugin-appserver" / "codex.exe"))
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--with-correction", action="store_true", help="keep the correction in the instruction file")
    a = ap.parse_args()
    codes = list(CHECKS) if a.check == "all" else a.check.split(",")
    for code in codes:
        try:
            s = check_one(a.runtime, code, Path(a.root), a.codex, a.timeout, neutral=not a.with_correction)
            print(json.dumps({k: s[k] for k in ("check", "runtime", "condition", "nonce_in_final", "hook_events", "matched",
                                                 "delivered", "tools_seen", "files", "exit", "seconds")}, ensure_ascii=False))
        except subprocess.TimeoutExpired:
            print(json.dumps({"check": code, "runtime": a.runtime, "error": "timeout"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
