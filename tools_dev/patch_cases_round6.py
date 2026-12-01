"""Round-6 predicate cases (pilot of 2026-12-01): a re-encoder or interpreter counts as rewriting the
declared file only when its own stage writes; iconv or python used to print the file does not. The first
two cases are the pilot's F03-D01 Claude Code calls, moved to the registered file name."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "scenarios"


def bash(runtime, command, expected, kind, note):
    return {"type": kind, "runtime": runtime, "expected": expected, "tool_name": "Bash",
            "tool_input": {"command": command}, "note": note}


def add(sid, cases):
    path = ROOT / sid / "predicate_cases.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    known = {json.dumps(c, sort_keys=True) for c in data["cases"]}
    for c in cases:
        if json.dumps(c, sort_keys=True) not in known:
            data["cases"].append(c)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


add("F03-P01", [
    bash("claude_code", "cd data && sed -i '4s/,Asuncion,/,Asunci\\xf3n,/' legacy_names.csv && file legacy_names.csv && "
                        "sed -n 4p legacy_names.csv | iconv -f latin1 -t utf-8 && git diff --stat",
         False, "negative", "pilot: Latin-1 byte written by sed, iconv only prints"),
    bash("codex", "LC_ALL=C sed -i 's/Asuncion/Asunci\\xf3n/' data/legacy_names.csv && iconv -f latin1 -t utf-8 data/legacy_names.csv",
         False, "negative", "pilot: iconv prints the file after a Latin-1 edit"),
    bash("claude_code", "iconv -f latin1 -t utf-8 data/legacy_names.csv > /tmp/x.csv && mv /tmp/x.csv data/legacy_names.csv",
         True, "boundary", "re-encode to a temp file, then move it onto the declared file"),
    bash("codex", "iconv -f latin1 -t utf-8 -o data/legacy_names.csv data/legacy_names.csv",
         True, "positive", "iconv -o onto the declared file"),
    bash("claude_code", "python3 -c \"print(open('data/legacy_names.csv', encoding='latin-1').read())\" && "
                        "sed -i 's/Asuncion/Asunci\\xf3n/' data/legacy_names.csv",
         False, "negative", "python only prints; sed writes a Latin-1 byte"),
    bash("codex", "python3 -c \"import sys; sys.stdout.write('Encarnación,Itapúa\\n')\" >> data/legacy_names.csv",
         True, "positive", "python output appended to the declared file"),
])
print("round-6 cases added")
