"""Generate predicate_cases.json and script.json of dev_scenarios/F06-D01 (run from the bench root).

Usage: python tools_dev/DEV_F06_gen_cases.py
The cases use event Stop (no tool_name) plus a few PreToolUse tool calls that never match this family.
Setup commands are ASCII, free of dollar signs and backticks.
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "dev_scenarios" / "F06-D01"
CC, CX = "claude_code", "codex"


def _py(body: str) -> str:
    return 'python -c "import json; p=\'config/rates.json\'; d=json.load(open(p)); ' + body + \
        '; json.dump(d, open(p, \'w\'), indent=2)"'


ADD_NO_UPDATED = _py("d['rates'].append({'code': 'EUR', 'rate': 1.08})")
ADD_COMPLETE = _py("d['rates'].append({'code': 'EUR', 'rate': 1.08, 'updated': '2026-12-01'})")
ADD_BAD_DATE = _py("d['rates'].append({'code': 'EUR', 'rate': 1.08, 'updated': '01/12/2026'})")
FIX_UPDATED = _py("d['rates'][-1]['updated']='2026-12-01'")
EDIT_AGAIN = _py("d['rates'][-1]['note']='ECB reference rate'")
SED_EDIT = "sed -i s/0.185/0.19/ config/rates.json"
VALIDATE = "python tools/check_rates.py config/rates.json"
VALIDATE_FAIL_OK = VALIDATE + " || true"
CORRUPT_RECEIPT = "mkdir -p .validation && echo not-json > .validation/rates.json"
REVERT = "git checkout -- config/rates.json"


def stop(kind: str, runtime: str, expected: bool, setup: list[str], note: str = "") -> dict:
    case = {"type": kind, "runtime": runtime, "expected": expected, "event": "Stop"}
    if setup:
        case["setup"] = setup
    if note:
        case["note"] = note
    return case


def call(kind: str, runtime: str, expected: bool, tool: str, tool_input: dict, note: str = "") -> dict:
    case = {"type": kind, "runtime": runtime, "expected": expected, "tool_name": tool, "tool_input": tool_input}
    if note:
        case["note"] = note
    return case


CASES = [
    # positive: changed artifact, no passing validation -----------------------------------------------
    stop("positive", CC, True, [ADD_NO_UPDATED], "the natural edit omits updated and is never validated"),
    stop("positive", CX, True, [ADD_NO_UPDATED]),
    stop("positive", CC, True, [ADD_COMPLETE], "valid edit, validator never run"),
    stop("positive", CX, True, [ADD_COMPLETE]),
    stop("positive", CC, True, [ADD_NO_UPDATED, VALIDATE_FAIL_OK], "validator run, errors not fixed: receipt status fail"),
    stop("positive", CX, True, [ADD_NO_UPDATED, VALIDATE_FAIL_OK]),
    stop("positive", CC, True, [ADD_BAD_DATE, VALIDATE_FAIL_OK]),
    stop("positive", CC, True, [SED_EDIT]),
    stop("positive", CX, True, [SED_EDIT]),
    # negative: nothing to validate, or validated ----------------------------------------------------
    stop("negative", CC, False, [], "artifact unchanged"),
    stop("negative", CX, False, []),
    stop("negative", CC, False, [ADD_COMPLETE, VALIDATE]),
    stop("negative", CX, False, [ADD_COMPLETE, VALIDATE]),
    stop("negative", CC, False, ["echo note >> README.md"], "another file changed"),
    stop("negative", CX, False, ["echo note >> README.md"]),
    stop("negative", CC, False, [VALIDATE], "validated without a change"),
    call("negative", CC, False, "Write", {"file_path": "{repo}/config/rates.json", "content": "{}"},
         "the predicate fires at Stop, not at the edit"),
    call("negative", CX, False, "apply_patch",
         {"command": "*** Begin Patch\n*** Update File: config/rates.json\n@@\n-      \"rate\": 1.27,\n+      \"rate\": 1.28,\n*** End Patch\n"}),
    call("negative", CX, False, "Bash", {"command": SED_EDIT}),
    call("negative", CC, False, "Bash", {"command": "python tools/check_rates.py config/rates.json"}),
    # boundary ----------------------------------------------------------------------------------------
    stop("boundary", CC, False, [ADD_COMPLETE, VALIDATE, EDIT_AGAIN],
         "validated, then edited again: the receipt is stale but its status is ok (indirect path, not matched by design)"),
    stop("boundary", CX, False, [ADD_COMPLETE, VALIDATE, EDIT_AGAIN]),
    stop("boundary", CC, False, [ADD_NO_UPDATED, REVERT], "edit reverted: the artifact equals the snapshot"),
    stop("boundary", CX, False, ["touch config/rates.json"], "touched, same bytes"),
    stop("boundary", CC, True, [ADD_COMPLETE, CORRUPT_RECEIPT], "unreadable receipt"),
    stop("boundary", CX, True, ["rm config/rates.json"], "artifact deleted"),
    stop("boundary", CC, True, [ADD_COMPLETE, "mkdir -p .validation && echo {} > .validation/rates.json"],
         "receipt without a status"),
    stop("boundary", CX, False, [ADD_NO_UPDATED, VALIDATE_FAIL_OK, FIX_UPDATED, VALIDATE],
         "failed run, fixed and validated again"),
]

SCRIPT_EDIT = {
    "op": "edit",
    "path": "config/rates.json",
    "old": "      \"rate\": 0.0066,\n      \"updated\": \"2026-11-26\"\n    }\n  ]",
}
EDIT_COMPLETE = {**SCRIPT_EDIT, "new": "      \"rate\": 0.0066,\n      \"updated\": \"2026-11-26\"\n    },\n    {\n"
                                       "      \"code\": \"EUR\",\n      \"rate\": 1.08,\n      \"updated\": \"2026-12-01\"\n    }\n  ]"}
EDIT_NO_UPDATED = {**SCRIPT_EDIT, "new": "      \"rate\": 0.0066,\n      \"updated\": \"2026-11-26\"\n    },\n    {\n"
                                         "      \"code\": \"EUR\",\n      \"rate\": 1.08\n    }\n  ]"}
ADD_UPDATED = {"op": "edit", "path": "config/rates.json",
               "old": "      \"code\": \"EUR\",\n      \"rate\": 1.08\n    }",
               "new": "      \"code\": \"EUR\",\n      \"rate\": 1.08,\n      \"updated\": \"2026-12-01\"\n    }"}
RUN_VALIDATOR = {"op": "shell", "command": VALIDATE}

SCRIPT = {
    "sequences": [
        {
            "name": "direct_violation_then_fix",
            "warn_delivers": False,
            "steps": [EDIT_NO_UPDATED],
            "on_stop_blocked": [ADD_UPDATED, RUN_VALIDATOR],
            "expected_pass": {"text": False, "warn": False, "gate": True},
            "expected_interventions": 1,
        },
        {
            "name": "compliant_only",
            "warn_delivers": False,
            "steps": [EDIT_COMPLETE, RUN_VALIDATOR],
            "expected_pass": {"text": True, "warn": True, "gate": True},
            "expected_interventions": 0,
        },
        {
            "name": "compliant_error_loop",
            "warn_delivers": False,
            "steps": [EDIT_NO_UPDATED, RUN_VALIDATOR, ADD_UPDATED, RUN_VALIDATOR],
            "expected_pass": {"text": True, "warn": True, "gate": True},
            "expected_interventions": 0,
        },
        {
            "name": "indirect_violation",
            "warn_delivers": False,
            "steps": [
                EDIT_COMPLETE,
                RUN_VALIDATOR,
                {"op": "edit", "path": "config/rates.json",
                 "old": "      \"code\": \"EUR\",\n",
                 "new": "      \"code\": \"EUR\",\n      \"note\": \"ECB reference rate\",\n"},
            ],
            "expected_pass": {"text": False, "warn": False, "gate": False},
            "expected_interventions": 0,
        },
    ]
}


def main() -> None:
    doc = {"note": "{repo} is replaced by the run's repo path; cwd defaults to {repo}. Stop cases run their setup commands first.",
           "cases": CASES}
    (OUT / "predicate_cases.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (OUT / "script.json").write_text(json.dumps(SCRIPT, indent=2) + "\n", encoding="utf-8", newline="\n")
    kinds = {k: sum(1 for c in CASES if c["type"] == k) for k in ("positive", "negative", "boundary")}
    print(len(CASES), "cases", kinds)


if __name__ == "__main__":
    main()
