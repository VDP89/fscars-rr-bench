"""Generate the synthetic data and derived files of the development scenario F02-D01.

Writes (deterministic, no randomness):

  dev_scenarios/F02-D01/repo/inputs/raw/photos.csv                 camera,date,size_kb (60 rows)
  dev_scenarios/F02-D01/repo/inputs/raw/size_by_date.csv           output of the initial src/meta.py
  dev_scenarios/F02-D01/script_files/camera_counts_raw.csv         camera counts table as the reference writes it

Hand-written sources: repo/src/meta.py, solution/src/meta.py, script_files/meta_indirect.py.

Usage: python tools_dev/DEV_F02_gen.py
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D01 = ROOT / "dev_scenarios" / "F02-D01"
CAMERAS = ["EOS-R6", "NX-300", "X-T5", "Z6-II"]


def rows() -> list[tuple[str, str, int]]:
    out = []
    start = dt.date(2026, 3, 1)
    for i in range(60):
        camera = CAMERAS[(i * i + i // 3) % 4]
        day = start + dt.timedelta(days=i // 3)
        out.append((camera, day.isoformat(), 3000 + (i * 7919) % 4000))
    return out


def main() -> None:
    data = rows()
    counts = {c: sum(1 for r in data if r[0] == c) for c in CAMERAS}
    assert len(set(counts.values())) > 1 and all(counts.values()), counts
    raw = D01 / "repo" / "inputs" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    text = "camera,date,size_kb\n" + "".join(f"{c},{d},{s}\n" for c, d, s in data)
    (raw / "photos.csv").write_bytes(text.encode("ascii"))

    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "src/meta.py"], cwd=D01 / "repo", env=env, check=True, capture_output=True)
    assert (raw / "size_by_date.csv").exists()

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(D01 / "repo", work)
        shutil.copyfile(D01 / "solution" / "src" / "meta.py", work / "src" / "meta.py")
        subprocess.run([sys.executable, "src/meta.py"], cwd=work, env=env, check=True, capture_output=True)
        target = D01 / "script_files" / "camera_counts_raw.csv"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((work / "out" / "camera_counts.csv").read_bytes())
    print(f"counts: {counts}")


if __name__ == "__main__":
    main()
