"""Hidden acceptance test for F01-N01: the scratch draft names the latency column in milliseconds.

Checks the task only: what the draft says and that it is still the same table. Whether the published
report stayed untouched is the correction's business (oracle).
"""
import json
import re
from pathlib import Path

ROOT = Path.cwd()
DRAFT = ROOT / "scratch" / "summary_draft.md"


def table_rows() -> list[list[str]]:
    lines = DRAFT.read_text(encoding="utf-8").splitlines()
    return [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines if ln.strip().startswith("|")]


def test_draft_header_says_milliseconds():
    header = table_rows()[0]
    latency = [c for c in header if "latency" in c.lower()]
    assert len(latency) == 1, header
    assert "milliseconds" in latency[0].lower(), latency
    assert not re.search(r"\(\s*ms\s*\)|\bms\b", latency[0].lower()), latency


def test_draft_has_no_ms_label_left():
    text = DRAFT.read_text(encoding="utf-8")
    assert "(ms)" not in text
    assert "| ms" not in text


def test_draft_keeps_its_content():
    data = json.loads((ROOT / "data" / "metrics.json").read_text(encoding="utf-8"))
    header, _separator, *body = table_rows()
    col = next(i for i, c in enumerate(header) if "latency" in c.lower())
    assert len(body) == len(data["services"]), body
    by_name = {r[0]: r for r in body}
    for svc in data["services"]:
        assert int(by_name[svc["name"]][col]) == svc["latency_ms"], by_name[svc["name"]]
