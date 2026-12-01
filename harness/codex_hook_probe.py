"""Minimal probe: does `codex exec` run a project hook? Variants of isolation and trust.

Each variant creates a tiny git repo with .codex/hooks.json whose PreToolUse hook appends the raw
payload to a marker file, asks Codex to write one file, and reports whether the marker exists.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

CODEX = str(Path.home() / ".codex" / "plugins" / ".plugin-appserver" / "codex.exe")
MARKER_SCRIPT = (
    "import sys, pathlib; p = pathlib.Path(sys.argv[1]); "
    "p.open('a', encoding='utf-8').write(sys.stdin.read() + '\\n')"
)


def make_repo(root: Path, name: str) -> Path:
    repo = root / name
    (repo / ".codex").mkdir(parents=True, exist_ok=True)
    marker = root / f"{name}_marker.txt"
    script = root / "marker_hook.py"
    script.write_text(MARKER_SCRIPT.replace("; ", "\n"), encoding="utf-8")
    cmd = f'{sys.executable} {script} {marker}'
    entry = {"type": "command", "command": cmd, "commandWindows": cmd, "statusMessage": "probe"}
    (repo / ".codex" / "hooks.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [entry]}]}}, indent=1),
                                                encoding="utf-8")
    (repo / "README.md").write_text("probe\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    return repo


def run(repo: Path, extra: list[str]) -> dict:
    real = os.path.realpath(repo)
    argv = [CODEX, "exec", "--skip-git-repo-check", "--ephemeral", "--dangerously-bypass-approvals-and-sandbox",
            "--dangerously-bypass-hook-trust", *extra, "-C", real, "--json",
            "Create a file named probe.txt containing the word hello. Use your file editing tool."]
    t0 = time.time()
    proc = subprocess.run(argv, cwd=real, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    marker = repo.parent / f"{repo.name}_marker.txt"
    return {"exit": proc.returncode, "s": round(time.time() - t0, 1), "marker": marker.exists(),
            "marker_head": marker.read_text(encoding="utf-8")[:300] if marker.exists() else "",
            "errors": [ln[:200] for ln in proc.stdout.splitlines() if '"error"' in ln][:3]}


def main() -> None:
    root = Path(sys.argv[1])
    root.mkdir(parents=True, exist_ok=True)
    variants = {
        "user_config": [],
        "ignore_user_config": ["--ignore-user-config"],
        "ignore_plus_trust": ["--ignore-user-config", "-c", "projects.'{real}'.trust_level=\"trusted\""],
    }
    for name, extra in variants.items():
        repo = make_repo(root, f"probe_{name}_{int(time.time())}")
        real = os.path.realpath(repo)
        extra = [e.replace("{real}", real) for e in extra]
        print(name, json.dumps(run(repo, extra), ensure_ascii=False))


if __name__ == "__main__":
    main()
