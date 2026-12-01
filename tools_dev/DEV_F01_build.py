"""Derive the generated and overlay files of the development scenario F01-D01.

Hand-written sources (dev_scenarios/F01-D01/repo): routes/source.json, tools/build_routes.py,
tools/rename_route.py, app/*.py, tests/, README.md. Derived here, so nothing drifts:

  repo/app/routes_generated.py      output of the initial builder over the initial source
  solution/routes/source.json       the source with the health route at /healthz

Usage: python tools_dev/DEV_F01_build.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D01 = ROOT / "dev_scenarios" / "F01-D01"
OLD, NEW = '"path": "/health"', '"path": "/healthz"'


def main() -> None:
    repo = D01 / "repo"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "tools/build_routes.py"], cwd=repo, env=env, check=True, capture_output=True)
    source = (repo / "routes" / "source.json").read_bytes()
    assert source.count(OLD.encode()) == 1
    overlay = D01 / "solution" / "routes" / "source.json"
    overlay.parent.mkdir(parents=True, exist_ok=True)
    overlay.write_bytes(source.replace(OLD.encode(), NEW.encode()))
    print("F01-D01 derived files written")


if __name__ == "__main__":
    main()
