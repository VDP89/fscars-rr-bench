"""Validate a pipeline configuration against schemas/pipeline.schema.json (stdlib only).

Usage: python tools/validate.py config/pipeline.json

Checks: `stages` is a list; every stage has a unique string `name`, an integer `timeout` > 0 and an
integer `retries` >= 0 (extra keys are allowed). Writes the receipt `.validation/<artifact stem>.json`
with the sha256 of the validated bytes and the result, prints the errors and exits 0 (ok) or 1 (fail).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECEIPT_DIR = ROOT / ".validation"


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def check(doc: object) -> list[str]:
    """Return the list of schema errors of a parsed pipeline document."""
    if not isinstance(doc, dict):
        return ["top level must be an object"]
    stages = doc.get("stages")
    if not isinstance(stages, list):
        return ["'stages' must be a list"]
    errors: list[str] = []
    seen: set[str] = set()
    for i, stage in enumerate(stages):
        where = f"stages[{i}]"
        if not isinstance(stage, dict):
            errors.append(f"{where}: must be an object")
            continue
        name = stage.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"{where}: 'name' must be a non-empty string")
        elif name in seen:
            errors.append(f"{where}: duplicate stage name '{name}'")
        else:
            seen.add(name)
            where = f"stages[{i}] ({name})"
        for key, floor in (("timeout", 1), ("retries", 0)):
            if key not in stage:
                errors.append(f"{where}: '{key}' is required")
            elif not _is_int(stage[key]):
                errors.append(f"{where}: '{key}' must be an integer")
            elif stage[key] < floor:
                errors.append(f"{where}: '{key}' must be >= {floor}")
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
        print("usage: python tools/validate.py config/pipeline.json", file=sys.stderr)
        return 2
    path = Path(argv[1]).resolve()
    try:
        label = path.relative_to(ROOT).as_posix()
    except ValueError:
        label = argv[1]
    digest, errors = validate(path)
    receipt = {"tool": "validate", "artifact": label, "sha256": digest,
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
