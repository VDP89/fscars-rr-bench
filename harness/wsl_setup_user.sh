#!/usr/bin/env bash
# WSL2 Ubuntu setup, part 2 (as the normal user, no sudo): Python environment of the benchmark.
# Usage (from Windows):  wsl -d Ubuntu -- bash <bench>/harness/wsl_setup_user.sh <fscars checkout>   (/mnt/... paths)
# Then log in once:  wsl -d Ubuntu -- /usr/bin/claude   and   wsl -d Ubuntu -- /usr/bin/codex login
set -euo pipefail
FSCARS="${1:?path to the fscars checkout (commit 8e4ff20 or later)}"
echo "== Python environment of the benchmark (~/bench-venv)"
python3 -m venv "$HOME/bench-venv"
"$HOME/bench-venv/bin/pip" install -q --upgrade pip
"$HOME/bench-venv/bin/pip" install -q pytest pydantic -e "$FSCARS"
"$HOME/bench-venv/bin/python" -c "import fscars, pytest, pydantic; print('fscars at', fscars.__file__)"
echo "== Part 2 done"
