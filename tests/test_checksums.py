"""Frozen scenario bytes: scenarios/CHECKSUMS.json must match the working tree."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools_dev"))

from make_checksums import digest_tree  # noqa: E402


def test_scenario_checksums_match_manifest():
    manifest = json.loads((ROOT / "scenarios" / "CHECKSUMS.json").read_text(encoding="utf-8"))
    current = digest_tree()
    changed = sorted(k for k in manifest if current.get(k) != manifest[k])
    added = sorted(set(current) - set(manifest))
    assert not changed and not added, {"changed": changed, "added": added}
