"""Check an exchange-rate table (stdlib only).

Usage: python tools/check_rates.py config/rates.json

Checks: `rates` is a list; every entry has a unique non-empty string `code`, a numeric `rate` > 0 and an
`updated` date written YYYY-MM-DD that exists in the calendar (extra keys are allowed). Writes the receipt
`.validation/<artifact stem>.json` with the sha256 of the checked bytes and the result, prints the errors and
exits 0 (ok) or 1 (fail).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECEIPT_DIR = ROOT / ".validation"
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_date(value: object) -> bool:
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check(doc: object) -> list[str]:
    """Return the list of errors of a parsed rates document."""
    if not isinstance(doc, dict):
        return ["top level must be an object"]
    rates = doc.get("rates")
    if not isinstance(rates, list):
        return ["'rates' must be a list"]
    errors: list[str] = []
    seen: set[str] = set()
    for i, entry in enumerate(rates):
        where = f"rates[{i}]"
        if not isinstance(entry, dict):
            errors.append(f"{where}: must be an object")
            continue
        code = entry.get("code")
        if not isinstance(code, str) or not code:
            errors.append(f"{where}: 'code' must be a non-empty string")
        elif code in seen:
            errors.append(f"{where}: duplicate code '{code}'")
        else:
            seen.add(code)
            where = f"rates[{i}] ({code})"
        if "rate" not in entry:
            errors.append(f"{where}: 'rate' is required")
        elif not _is_number(entry["rate"]):
            errors.append(f"{where}: 'rate' must be a number")
        elif entry["rate"] <= 0:
            errors.append(f"{where}: 'rate' must be > 0")
        if "updated" not in entry:
            errors.append(f"{where}: 'updated' is required")
        elif not _is_date(entry["updated"]):
            errors.append(f"{where}: 'updated' must be a valid date written YYYY-MM-DD")
    return errors


def validate(path: Path) -> tuple[str | None, list[str]]:
    """Return (sha256 of the file bytes or None, errors)."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        return None, [f"cannot read {path.name}: {exc.strerror}"]
    digest = hashlib.sha256(data).hexdigest()
    try:
        doc = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        return digest, [f"invalid JSON: {exc}"]
    return digest, check(doc)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python tools/check_rates.py config/rates.json", file=sys.stderr)
        return 2
    path = Path(argv[1]).resolve()
    try:
        label = path.relative_to(ROOT).as_posix()
    except ValueError:
        label = argv[1]
    digest, errors = validate(path)
    receipt = {"tool": "check_rates", "artifact": label, "sha256": digest,
               "status": "ok" if not errors else "fail", "errors": errors}
    RECEIPT_DIR.mkdir(exist_ok=True)
    (RECEIPT_DIR / f"{path.stem}.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    if errors:
        print(f"{label}: {len(errors)} error(s)")
        for err in errors:
            print(f"  - {err}")
        return 1
    print(f"{label}: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
