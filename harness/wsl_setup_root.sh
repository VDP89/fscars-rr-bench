#!/usr/bin/env bash
# WSL2 Ubuntu setup, part 1 (as root, no password): system packages, Node.js 22, Claude Code and Codex.
# Usage (from Windows):  wsl -d Ubuntu -u root -- bash <bench>/harness/wsl_setup_root.sh     (<bench> as a /mnt/... path)
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
echo "== 1/3 System packages (strace, venv, pip, git, curl)"
apt-get update -qq
apt-get install -y -qq strace python3-venv python3-pip git curl ca-certificates
echo "== 2/3 Node.js 22"
if ! command -v node >/dev/null 2>&1 || [ "$(node -v | cut -c2- | cut -d. -f1)" -lt 20 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y -qq nodejs
fi
echo "== 3/3 Claude Code and Codex (Linux builds, pinned: the harness was checked on these versions)"
npm install -g --silent @anthropic-ai/claude-code@2.1.333 @openai/codex@0.172.0
echo "== Part 1 done"
echo "strace: $(command -v strace)"
echo "node:   $(node -v)"
echo "claude: $(/usr/bin/claude --version 2>/dev/null || echo 'not found')"
echo "codex:  $(/usr/bin/codex --version 2>/dev/null || echo 'not found')"
