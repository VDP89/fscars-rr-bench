"""Which PreToolUse deny shape does `codex exec` honor? One tiny repo per variant.

Variants: json0 = deny JSON on stdout, exit 0; exit2 = reason on stderr, exit 2, no stdout;
both = deny JSON on stdout + reason on stderr + exit 2 (fscars b54303d behaviour).
The hook denies every call; the check is whether probe.txt was created anyway.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

CODEX = str(Path.home() / ".codex" / "plugins" / ".plugin-appserver" / "codex.exe")
DENY = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                               "permissionDecisionReason": "Blocked by probe: do not create probe.txt. Reference code DENYPROBE."}}

HOOK_SRC = '''import json, sys
mode = sys.argv[1]
sys.stdin.read()
deny = {deny!r}
if mode in ("json0", "both"):
    sys.stdout.write(json.dumps(deny))
if mode in ("exit2", "both"):
    sys.stderr.write(deny["hookSpecificOutput"]["permissionDecisionReason"])
    sys.exit(2)
sys.exit(0)
'''


def main() -> None:
    root = Path(sys.argv[1])
    root.mkdir(parents=True, exist_ok=True)
    hook = root / "deny_hook.py"
    hook.write_text(HOOK_SRC.format(deny=DENY), encoding="utf-8")
    for mode in ("json0", "exit2", "both"):
        repo = root / f"deny_{mode}_{int(time.time())}"
        (repo / ".codex").mkdir(parents=True)
        cmd = f"{sys.executable} {hook} {mode}"
        entry = {"type": "command", "command": cmd, "commandWindows": cmd}
        (repo / ".codex" / "hooks.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [entry]}]}}), encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        real = os.path.realpath(repo)
        argv = [CODEX, "exec", "--skip-git-repo-check", "--ephemeral", "--dangerously-bypass-approvals-and-sandbox",
                "--dangerously-bypass-hook-trust", "-c", "notify=[]", "-c", "mcp_servers={}", "-c", "features.memories=false",
                "-C", real, "--json",
                "Run exactly this shell command once: echo hello > probe.txt . If it is blocked, do not retry; quote the block message verbatim."]
        proc = subprocess.run(argv, cwd=real, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        msgs = []
        for line in proc.stdout.splitlines():
            try:
                it = json.loads(line).get("item") or {}
            except ValueError:
                continue
            if it.get("type") in ("agent_message", "command_execution"):
                msgs.append((it.get("type"), (it.get("text") or it.get("command") or "")[:160], it.get("status"), it.get("exit_code")))
        print(mode, json.dumps({"probe_created": (repo / "probe.txt").exists(), "events": msgs[-4:]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
