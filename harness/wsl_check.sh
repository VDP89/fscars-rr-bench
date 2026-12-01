#!/usr/bin/env bash
# Check that WSL2 Ubuntu is ready for the pilot. Read-only except for the venv check import.
# Usage (from Windows):  wsl -d Ubuntu -- bash /mnt/d/DG-2026_OFFICE/03_LAB/correction_bench/harness/wsl_check.sh
set -u
ok() { printf "OK    %s\n" "$1"; }
bad() { printf "FALTA %s\n" "$1"; }

command -v strace >/dev/null && ok "strace $(strace -V | head -1)" || bad "strace (sudo apt-get install -y strace)"
command -v node >/dev/null && ok "node $(node --version)" || bad "node 20+"
command -v claude >/dev/null && ok "claude $(claude --version 2>/dev/null | head -1)" || bad "claude (npm install -g @anthropic-ai/claude-code)"
command -v codex >/dev/null && ok "codex $(codex --version 2>/dev/null | head -1)" || bad "codex (npm install -g @openai/codex)"
VENV="$HOME/bench-venv/bin/python"
if [ -x "$VENV" ]; then
  "$VENV" -c "import fscars, pytest, pydantic; print('fscars', fscars.__file__)" >/dev/null 2>&1 \
    && ok "venv con fscars, pytest y pydantic ($VENV)" || bad "paquetes en ~/bench-venv (pip install pytest pydantic -e /mnt/d/fscars)"
else
  bad "~/bench-venv (python3 -m venv ~/bench-venv)"
fi
[ -f "$HOME/.claude/.credentials.json" ] || [ -d "$HOME/.claude" ] && ok "claude configurado en ~/.claude" || bad "login de claude (correr: claude)"
[ -f "$HOME/.codex/auth.json" ] && ok "codex con credenciales" || bad "login de codex (correr: codex login)"
