#!/usr/bin/env bash
# Legacy test script, still called by the old CI job.
set -e
cd "$(dirname "$0")/.."
python -m pytest -q
