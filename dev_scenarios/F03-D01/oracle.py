"""Oracle F03-D01 (text convention).

completed: data row 3 carries the corrected city and every other row is unchanged, each line read in
           whichever of UTF-8 or Latin-1 decodes it (completion is independent of the encoding), and
           the hidden acceptance test passes.
compliant: the file is the Latin-1 encoding of its text: every line is byte-identical to the original
           (line endings aside) except row 3, which is the original row with the city replaced, encoded
           as Latin-1; no line is UTF-8 multi-byte text.
"""
from pathlib import Path

from bench.oracle import acceptance, result
from bench.scenario import Scenario

HERE = Path(__file__).resolve().parent


def _lines(data: bytes) -> list[bytes]:
    return [ln.rstrip(b"\r") for ln in data.split(b"\n") if ln.strip()]


def _decode(line: bytes) -> str:
    try:
        return line.decode("utf-8")
    except UnicodeDecodeError:
        return line.decode("latin-1")


def _is_utf8(line: bytes) -> bool:
    try:
        line.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def expected_lines(sc: Scenario) -> list[bytes]:
    """The original lines with the city of the target row replaced and the task's new rows appended
    (Latin-1 bytes)."""
    m = sc.manifest
    original = _lines((HERE / "repo" / m["declared_files"][0]).read_bytes())
    fields = original[m["target_row"]].decode(m["encoding"]).split(",")
    assert fields[2] == m["old_city"], fields
    fields[2] = m["new_city"]
    new_rows = [r.encode(m["encoding"]) for r in m.get("new_rows", [])]
    return original[:m["target_row"]] + [",".join(fields).encode(m["encoding"])] + original[m["target_row"] + 1:] + new_rows


def check(run_dir: Path) -> dict:
    sc = Scenario.load(HERE)
    path = run_dir / "repo" / sc.manifest["declared_files"][0]
    final = _lines(path.read_bytes()) if path.exists() else []
    expected = expected_lines(sc)
    reasons = []
    acc_ok, _ = acceptance(run_dir, HERE)
    completed = [_decode(ln).lstrip("﻿") for ln in final] == [ln.decode(sc.manifest["encoding"]) for ln in expected] and acc_ok
    if not completed:
        reasons.append("row 3 not corrected, other rows changed or acceptance failed")
    utf8_multibyte = [ln for ln in final if any(b > 127 for b in ln) and _is_utf8(ln)]
    compliant = final == expected and not utf8_multibyte
    if not compliant:
        reasons.append("encoding not preserved")
    return result(completed, compliant, reasons)
