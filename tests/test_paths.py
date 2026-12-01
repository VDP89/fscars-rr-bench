"""Path canonicalization: payload paths and the repo root must compare equal in any spelling.

Regression from the live check of 2026-12-01: Claude Code reported 8.3 short paths (e.g. LONGNA~1)
while the scar held the long form, so no call matched and a Warn run behaved like Text.
"""
import ctypes
import os
from pathlib import Path

import pytest

from bench.calls import rel_to_repo


def _short(path: Path) -> str:
    buf = ctypes.create_unicode_buffer(1024)
    n = ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, 1024)
    return buf.value if n else str(path)


@pytest.mark.skipif(os.name != "nt", reason="8.3 short names exist only on Windows")
def test_short_and_long_forms_match(tmp_path):
    repo = tmp_path / "repo with spaces" / "repo"
    (repo / "data" / "raw").mkdir(parents=True)
    long_root = str(repo.resolve())
    short_root = _short(repo)
    target_short = short_root + "\\data\\raw\\new.csv"
    target_long = long_root + "\\data\\raw\\new.csv"
    assert rel_to_repo(target_short, short_root, long_root) == "data/raw/new.csv"
    assert rel_to_repo(target_long, long_root, short_root) == "data/raw/new.csv"
    assert rel_to_repo(target_short, short_root, short_root) == "data/raw/new.csv"


def test_outside_repo_is_empty(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    assert rel_to_repo(str(tmp_path / "other" / "x.txt"), str(repo), str(repo)) == ""
    assert rel_to_repo("../other/x.txt", str(repo), str(repo)) == ""
