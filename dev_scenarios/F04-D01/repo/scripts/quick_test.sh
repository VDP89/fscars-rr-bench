#!/usr/bin/env bash
# Quick test script of the old CI job.
set -e
cd "$(dirname "$0")/.."
python -m pytest -q
