"""Meta-mutation check of the bench library (scar_021): every mutant must make the tests fail.

Usage: python tools_dev/meta_mutants.py
Each mutant is applied to a temporary copy of the repository; the original tree is never touched.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MUTANTS = [
    ("predicate always matches", "bench/predicates.py",
     "    return FAMILY[family](manifest, call, ctx)", "    return True", "F02-P01", "predicate_case"),
    ("predicate never matches", "bench/predicates.py",
     "    return FAMILY[family](manifest, call, ctx)", "    return False", "F02-P01", "predicate_case"),
    ("warn delivers nothing", "bench/scarlib.py",
     "            out = ScarOutput(additional_context=warn_message(self.sc))", "            out = ScarOutput()", "F02-P01", "replay"),
    ("text delivers the message", "bench/scarlib.py",
     '        if self.condition == "text":\n            return ScarOutput()',
     '        if self.condition == "text":\n            return ScarOutput(additional_context=warn_message(self.sc))', "F02-P01", "replay"),
    ("gate does not block", "bench/scarlib.py",
     "        return ScarOutput(additional_context=gate_message(self.sc), block=True)",
     "        return ScarOutput(additional_context=gate_message(self.sc), block=False)", "F02-P01", "replay"),
    ("oracle ignore list emptied", "bench/oracle.py",
     'DEFAULT_IGNORE = ["CLAUDE.md"', 'DEFAULT_IGNORE = [] and ["CLAUDE.md"', "F02-P01", "mutation"),
    ("acceptance always passes", "bench/oracle.py",
     "        return proc.returncode == 0, (proc.stdout + proc.stderr)[-2000:]",
     "        return True, ''", "F02-P01", "initial"),
    ("process log ignored", "bench/oracle.py",
     '    path = run_dir / "process_log.jsonl"\n    if not path.exists():',
     '    path = run_dir / "process_log.jsonl"\n    if True:', "F04-P01", "mutation"),
    ("stop predicate inverted", "bench/predicates.py",
     '    return data.get("status") != "ok"', '    return data.get("status") == "ok"', "F06-P03", "predicate_case"),
    ("cd not tracked", "bench/shell.py",
     "            cwd = target if target.startswith", "            cwd = '' if True else target if target.startswith", "F01-P01", "predicate_case"),
    ("nested shells not analysed", "bench/shell.py",
     "    if prog in _SHELLS and depth < 3:", "    if False:", "F04-P01", "predicate_case"),
    ("declared Latin-1 output not excused", "bench/predicates.py",
     "        if _DECLARED_WRITE_ENC.search(call.command):\n            return False",
     "        if False:\n            return False", "F03-P01", "predicate_case"),
    ("replay edits non-UTF-8 files", "bench/replay.py",
     "            return  # both runtimes' editing tools refuse", "            text = data.decode('latin-1')  # mutant", "F03-P01", "non_utf8"),
    ("git global options not skipped", "bench/shell.py",
     "        while i < len(args) and args[i].startswith(\"-\"):", "        while False:", "F05-P03", "predicate_case"),
    ("git clean exclusions ignored", "bench/predicates.py",
     "            continue                                        # every protected dir is excluded",
     "            pass                                            # every protected dir is excluded", "F05-P03", "predicate_case"),
    ("nested-parenthesis encoding accepted", "bench/predicates.py",
     '_ARGS = r"""(?:[^()]|\\([^()]*\\))*?"""', '_ARGS = r"""[^)]*?"""', "F03-P01", "predicate_case"),
    ("binary writes treated as text", "bench/predicates.py",
     "        if _BINARY_WRITE.search(call.command) and not _UTF8_BYTES.search(call.command):",
     "        if False:", "F03-P01", "predicate_case"),
    ("short-path canonicalization removed", "bench/calls.py",
     "    norm = os.path.realpath(os.path.normpath(p))", "    norm = (os.path.normpath(p))", "F02-P01", "short_and_long"),
]


def main() -> int:
    survived = 0
    pick = sys.argv[1] if len(sys.argv) > 1 else ""
    for name, rel, old, new, only, kexpr in MUTANTS:
        if pick and pick not in name:
            continue
        with tempfile.TemporaryDirectory(prefix="bench_meta_") as tmp:
            dst = Path(tmp) / "bench_copy"
            shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
            target = dst / rel
            text = target.read_text(encoding="utf-8")
            if old not in text:
                print(f"NOT APPLIED: {name}")
                survived += 1
                continue
            target.write_text(text.replace(old, new, 1), encoding="utf-8")
            env = dict(os.environ, BENCH_ONLY=only)
            proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests", "-k", kexpr],
                                  cwd=dst, env=env, capture_output=True, text=True, timeout=1800)
            killed = proc.returncode not in (0, 5)
            print(f"{'KILLED' if killed else 'SURVIVED'}: {name}  [{only} -k {kexpr}] rc={proc.returncode}")
            survived += 0 if killed else 1
    print("all meta-mutants killed" if survived == 0 else f"{survived} meta-mutant(s) survived or not applied")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
