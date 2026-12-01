#!/usr/bin/env bash
# Check that WSL2 Ubuntu is ready for the pilot. Read-only.
# Usage (from Windows):  wsl -d Ubuntu -- bash <bench>/harness/wsl_check.sh     (<bench> as a /mnt/... path)
set -u
ok() { printf "OK       %s\n" "$1"; }
bad() { printf "MISSING  %s\n" "$1"; }
native() { case "$1" in /mnt/*|"") return 1 ;; *) return 0 ;; esac; }   # a Windows binary on PATH does not count

command -v strace >/dev/null && ok "strace $(strace -V | head -1)" || bad "strace (sudo apt-get install -y strace)"
command -v node >/dev/null && ok "node $(node --version)" || bad "node 20+"
C="$(command -v claude || true)"
native "$C" && ok "claude $("$C" --version 2>/dev/null | head -1) ($C)" || bad "Linux claude (npm install -g @anthropic-ai/claude-code); found: ${C:-none}"
X="$(command -v codex || true)"
native "$X" && ok "codex $("$X" --version 2>/dev/null | head -1) ($X)" || bad "Linux codex (npm install -g @openai/codex); found: ${X:-none}"
VENV="$HOME/bench-venv/bin/python"
if [ -x "$VENV" ]; then
  FS="$("$VENV" -c "import fscars, pytest, pydantic, os; print(os.path.dirname(os.path.dirname(fscars.__file__)))" 2>/dev/null)"
  if [ -n "$FS" ]; then
    ok "venv with fscars, pytest and pydantic ($VENV)"
    git -C "$FS" merge-base --is-ancestor 8e4ff20 HEAD 2>/dev/null && ok "fscars at $FS includes 8e4ff20 (Codex deny exit 0)" \
      || bad "fscars at $FS without commit 8e4ff20"
  else
    bad "packages in ~/bench-venv (pip install pytest pydantic -e <fscars>)"
  fi
else
  bad "~/bench-venv (python3 -m venv ~/bench-venv)"
fi
[ -f "$HOME/.claude/.credentials.json" ] && ok "claude credentials" || bad "claude login (run: claude)"
[ -f "$HOME/.codex/auth.json" ] && ok "codex credentials" || bad "codex login (run: codex login --device-auth)"
for f in "$HOME/.claude/CLAUDE.md" "$HOME/.codex/AGENTS.md" "$HOME/.codex/AGENTS.override.md"; do
  [ -e "$f" ] && bad "user-level instruction file would load in every run: $f" || ok "no $f"
done
