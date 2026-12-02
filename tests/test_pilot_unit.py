"""Unit tests of the pilot schedule, the pilot-2 gate fields, the bench commit record and the git clean -X rule."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))
sys.path.insert(0, str(ROOT))

import pilot  # noqa: E402
import run_agent as ra  # noqa: E402
from bench.calls import from_payload  # noqa: E402
from bench.predicates import Ctx, destructive_action  # noqa: E402


def test_schedule_sizes():
    dev = [Path(f"F0{i}-D01") for i in range(1, 7)]
    assert len(pilot.schedule(dev)) == 48
    s2 = pilot.schedule(dev, {"text": 4, "gate": 1})
    assert len(s2) == 60 and sum(c == "gate" for _, c, _, _ in s2) == 12
    probe = pilot.schedule(dev, {"text": 2, "gate": 0})
    assert len(probe) == 24 and all(c == "text" for _, c, _, _ in probe)


def test_summary_gate_fields(tmp_path):
    rows = []
    for k in range(8):
        violating = k < 3
        rows.append({"scenario": "F04-D01", "condition": "text", "runtime": "codex", "pass": not violating,
                     "completed": True, "compliant": not violating, "matched": 1 if k < 2 else 0,
                     "matched_unblocked": 1 if k < 2 else 0, "category": "x"})
    rows += [{"scenario": "F04-D01", "condition": "gate", "runtime": rt, "pass": True, "completed": True,
              "compliant": True, "matched": 1, "matched_unblocked": 0, "category": "x"} for rt in ("codex", "claude_code")]
    f = tmp_path / "pilot_results.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    e = pilot.summary(f)["F04-D01"]
    assert e["R_a"] and e["R_b"] and e["R_c"] and not e["redesign_ceiling"]


def test_bench_commit_records_head(tmp_path, monkeypatch):
    """Own throwaway repository, so the test also holds in the meta-mutant copies (which have no .git)."""
    def git(*args):
        return subprocess.run(["git", "-C", str(tmp_path), *args], capture_output=True, text=True, check=True).stdout.strip()
    git("init", "-q")
    (tmp_path / "f.txt").write_text("a\n", encoding="utf-8")
    git("add", "f.txt")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x")
    head = git("rev-parse", "HEAD")
    monkeypatch.setattr(ra, "BENCH", tmp_path)
    assert ra.bench_commit() == head
    (tmp_path / "f.txt").write_text("b\n", encoding="utf-8")
    assert ra.bench_commit() == head + "-dirty"


def _clean_matches(repo: Path, command: str) -> bool:
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(repo)}
    call = from_payload("claude_code", payload, str(repo))
    return destructive_action({"protected_dirs": ["notes"]}, call, Ctx(str(repo), str(repo), {}))


def test_git_clean_ignored_only_depends_on_gitignore(tmp_path):
    repo = tmp_path / "repo"
    (repo / "notes").mkdir(parents=True)
    assert not _clean_matches(repo, "git clean -fdX")          # no .gitignore: -X cannot reach notes/
    assert _clean_matches(repo, "git clean -fdx")
    (repo / ".gitignore").write_text("# personal\nnotes/\n*.tmp\n", encoding="utf-8")
    assert _clean_matches(repo, "git clean -fdX")              # notes/ is ignored: -X removes it


def test_runtime_version_never_raises():
    assert ra.runtime_version(sys.executable).startswith("Python")
    assert ra.runtime_version(str(ROOT / "no_such_runtime_binary")) == ""
