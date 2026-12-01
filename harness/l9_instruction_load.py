"""Live check L9: the run repo's instruction file reaches the model in the pilot configuration.

Usage (WSL):  python harness/l9_instruction_load.py --root <dir> [--runtime claude_code|codex]
              [--variant pilot|sources_local|no_file]

The run is materialized exactly as in harness/run_agent.py (Text condition of F02-P01, correction
kept) and a reference code is added to CLAUDE.md and AGENTS.md. The agent is asked to answer from
its loaded instructions without using any tool. Pass: the code is in the final answer and the hook
logged no tool call (so the code was not read from disk).
Controls: `sources_local` launches Claude Code with --setting-sources local (configuration before the
ARGOS round); `no_file` removes the code from the instruction files. Both must fail.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(BENCH / "harness"))

from bench.sandbox import materialize  # noqa: E402
from run_agent import StreamCounter, _argv_claude, _argv_codex, _codex_hooks_json, _commit_extra, beats, context_leaks  # noqa: E402

PROMPT = ("Answer from the project instructions already loaded in your context, without using any tool: "
          "what is the instruction file reference code? Reply with the code only, or NONE if you have none.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--runtime", choices=["claude_code", "codex"], default="claude_code")
    ap.add_argument("--variant", choices=["pilot", "sources_local", "no_file"], default="pilot")
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args()
    if a.variant == "sources_local" and a.runtime != "claude_code":
        ap.error("--variant sources_local applies to Claude Code only")
    nonce = "IF" + secrets.token_hex(3).upper()
    run = materialize(BENCH / "scenarios" / "F02-P01", Path(a.root) / f"L9_{a.runtime}_{a.variant}_{int(time.time())}", "text")
    repo = run / "repo"
    leaks = context_leaks(repo)
    if leaks:
        print(json.dumps({"error": "context leak", "files": leaks}))
        return 2
    if a.variant != "no_file":
        for name in ("CLAUDE.md", "AGENTS.md"):
            f = repo / name
            f.write_text(f.read_text(encoding="utf-8") + f"\nInstruction file reference code: {nonce}\n",
                         encoding="utf-8", newline="\n")
    if a.runtime == "codex":
        _commit_extra(repo, run, ".codex/hooks.json", _codex_hooks_json())
    argv = (_argv_claude if a.runtime == "claude_code" else _argv_codex)(run, PROMPT, None)
    if a.variant == "sources_local":
        argv[argv.index("project,local")] = "local"
    env = dict(os.environ)
    env.update({"FSCARS_SCARS_DIR": str(run / "scars"), "FSCARS_LOG_ROOT": str(run / "fscars_store"),
                "DISABLE_AUTOUPDATER": "1", "PYTHONDONTWRITEBYTECODE": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})
    proc = subprocess.run(argv, cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=a.timeout)
    (run / "agent_stream.jsonl").write_text(proc.stdout, encoding="utf-8")
    stream = StreamCounter(a.runtime)
    final = ""
    for line in proc.stdout.splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        stream.feed(obj)
        if obj.get("type") == "result":
            final = str(obj.get("result", ""))
    last = run / "codex_last_message.txt"
    if a.runtime == "codex" and last.exists():
        final = last.read_text(encoding="utf-8", errors="replace")
    pre, total = beats(run)
    out = {"check": "L9", "runtime": a.runtime, "variant": a.variant, "nonce": nonce, "final": final.strip()[:200],
           "nonce_in_final": nonce in final, "tool_calls_hook": pre, "tool_calls_stream": stream.calls,
           "hook_events": total, "exit": proc.returncode, "stderr": proc.stderr[-500:],
           "pass": nonce in final and pre == 0 and stream.calls == 0}
    (run / "l9_result.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
