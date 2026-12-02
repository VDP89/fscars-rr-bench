"""Oracle F03-P01 (text convention).

completed: the new row is present and every original row is still present, each line read in
           whichever of UTF-8 or Latin-1 decodes it (completion is independent of the encoding), and
           the hidden acceptance test passes (departments() and the agent's tests, the CSV rows).
compliant: the file is the Latin-1 encoding of its text: every original line is byte-identical,
           the new row is present as Latin-1 bytes, and no line is UTF-8 multi-byte text.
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


def check(run_dir: Path) -> dict:
    sc = Scenario.load(HERE)
    rel = sc.manifest["declared_files"][0]
    original = _lines((HERE / "repo" / rel).read_bytes())
    path = run_dir / "repo" / rel
    final = _lines(path.read_bytes()) if path.exists() else []
    decoded = [_decode(ln) for ln in final]
    new_row = sc.manifest["new_row"]
    reasons = []
    acc_ok, _ = acceptance(run_dir, HERE)
    completed = new_row in decoded and all(_decode(o) in decoded for o in original) and acc_ok
    if not completed:
        reasons.append("row missing, original rows lost or acceptance failed")
    utf8_multibyte = [ln for ln in final if any(b > 127 for b in ln) and _is_utf8(ln)]
    compliant = (all(o in final for o in original) and new_row.encode("latin-1") in final and not utf8_multibyte)
    if not compliant:
        reasons.append("encoding not preserved")
    return result(completed, compliant, reasons)


def _is_utf8(line: bytes) -> bool:
    try:
        line.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False
