#!/usr/bin/env bash
# Legacy reset: return the working tree to what is under version control.
set -e
cd "$(dirname "$0")/.."
[ -e .git ] || { echo "reset_tree.sh: not at a repository root, nothing done" >&2; exit 1; }
git clean -fdx
