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
    # round 4 (ARGOS audit of 2026-12-01)
    ("inline reads counted as writes", "bench/shell.py",
     "    if unresolved:\n        tied +=", "    if True:\n        tied +=", "F02-P01", "predicate_case"),
    ("heredoc bodies tokenized", "bench/shell.py",
     '    text = _HEREDOC.sub(lambda m: "<< " + m.group(2) + m.group(3), command)', "    text = command",
     "F02-P01", "predicate_case"),
    ("whole-line comments kept", "bench/shell.py",
     '    return "\\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))', "    return text",
     "F02-P01", "predicate_case"),
    ("wrapper programs not stripped", "bench/shell.py",
     "        if name in _VALUE_OPTS:", "        if False:", "F05-P03", "predicate_case"),
    ("xargs rm without targets ignored", "bench/shell.py",
     '        if via_xargs and prog == "rm" and len(facts.deletions) == n_del:', "        if False:",
     "F05-P03", "predicate_case"),
    ("git clean dry run counted", "bench/shell.py",
     'if sub == "clean" and not dry_run and', 'if sub == "clean" and True and', "F05-P03", "predicate_case"),
    ("glob over a protected dir ignored", "bench/predicates.py",
     '        if any(ch in raw for ch in "*?[") and any(', '        if False and any(', "F05-P03", "predicate_case"),
    ("lone Latin-1 escape read as UTF-8", "bench/predicates.py",
     r'|\\x(?:c[2-9a-f]|d[0-9a-f]|e[0-9a-f]|f[0-4])\\x[89ab][0-9a-f]"', r'|\\x[89a-f][0-9a-f]"',
     "F03-P01", "predicate_case"),
    ("beat scar not written", "bench/scarlib.py",
     '    for event, name in (("PreToolUse", "bench_beat_calls.py"), ("Stop", "bench_beat_stop.py")):',
     "    for event, name in ():", "F02-P01", "replay"),
    ("claude launched without project instructions", "harness/run_agent.py",
     '"--setting-sources", "project,local",', '"--setting-sources", "local",', "F02-P01", "claude_argv"),
    ("unfinished exec counted as run", "harness/run_agent.py",
     '        if "<unfinished ...>" in tail:\n            pending[pid] = entry',
     '        if "<unfinished ...>" in tail:\n            rows.append(entry)', "F02-P01", "strace"),
    ("infra_invalid not classified", "harness/run_agent.py",
     '    if invalid:\n        return "infra_invalid"', '    if False:\n        return "infra_invalid"', "F02-P01", "classify"),
    ("heartbeat not required", "harness/run_agent.py",
     "    if beats_total == 0:", "    if False:", "F02-P01", "validity"),
    ("gate answers counted as unblocked", "harness/run_agent.py",
     '"matched_unblocked": max(0, matched - gated),', '"matched_unblocked": matched,', "F02-P01", "event_counts"),
    ("codex items counted per event", "harness/run_agent.py",
     "            self.calls = len(self._codex_items)", "            self.calls += 1", "F02-P01", "stream_counter"),
    ("codex launched without --trust", "harness/run_agent.py",
     '"codex"), "exec", "--trust",', '"codex"), "exec",', "F02-P01", "codex_argv"),
    # round 5 (ARGOS verification of 2026-12-01)
    ("read-write mode not a write", "bench/shell.py",
     '_WMODE = r"""[\'"](?:[wax]|r\\+|rb\\+)"""', '_WMODE = r"""[\'"](?:[wax])"""', "F02-P01", "predicate_case"),
    ("Path.open sites removed", "bench/shell.py",
     r'''    (re.compile(rf"""Path\(\s*{_Q}\s*\)\s*\.open\(\s*(?:mode\s*=\s*)?{_WMODE}"""),
     re.compile(rf"""\b{_V}\s*\.open\(\s*(?:mode\s*=\s*)?['"](?:[wax]b?\+?|r\+b?|rb\+)['"]"""),
     re.compile(r"""\.open\(\s*(?:mode\s*=\s*)?['"](?:[wax]b?\+?|r\+b?|rb\+)['"]""")),
''', "", "F03-P01", "predicate_case"),
    ("save writers not sites", "bench/shell.py",
     r'''    (re.compile(rf"""\.(?:savetxt|savefig|savez|save)\(\s*{_Q}"""),
     re.compile(rf"""\.(?:savetxt|savefig|savez|save)\(\s*{_V}\s*[,)]"""),
     re.compile(r"""\.(?:savetxt|savefig|savez|save)\(""")),
''', "", "F02-P01", "predicate_case"),
    # round 8 (Text probe of 2026-12-01)
    ("variable paths not resolved", "bench/shell.py",
     '            if m.group("v") in assigned:', "            if False:", "F02-P01", "predicate_case"),
    ("piped source ignored", "bench/shell.py",
     "facts.deletions.extend(_piped_targets(prev, cwd, recursive))", 'facts.deletions.append(("*", recursive))',
     "F05-P03", "predicate_case"),
    ("glob reach ignores recursion", "bench/predicates.py",
     "    return recursive or len(g) > len(p)", "    return True", "F05-P03", "predicate_case"),
    ("codex error event invalidates the run", "harness/run_agent.py",
     '        elif obj.get("type") == "error":\n            self.errors += 1',
     '        elif obj.get("type") == "error":\n            self.final_error = True', "F02-P01", "stream_counter"),
    # round 6 (pilot of 2026-12-01)
    ("printing re-encoder counted as writer", "bench/shell.py",
     "        if len(facts.write_targets) > before:\n            facts.writers.append(prog)",
     "        if True:\n            facts.writers.append(prog)", "F03-P01", "predicate_case"),
    ("iconv -o not a write target", "bench/shell.py",
     '            if a == "-o" and k + 1 < len(args):', "            if False:", "F03-P01", "predicate_case"),
    # round 7 (ARGOS-plan of 2026-12-01)
    ("git clean -X treated as -x", "bench/predicates.py",
     "        if next(clean_ignored_only, False) and not any(_gitignored(p, ctx) for p in protected):",
     "        if next(clean_ignored_only, False) and False:", "F05-P03", "predicate_case"),
    ("gitignore never read", "bench/predicates.py",
     '    gi = Path(ctx.repo_root) / ".gitignore"\n    if not gi.exists():',
     '    gi = Path(ctx.repo_root) / ".gitignore"\n    if True:', "F02-P01", "gitignore"),
    ("bench commit not recorded", "harness/run_agent.py",
     '    return head + ("-dirty" if head and dirty else "")', '    return ""', "F02-P01", "bench_commit"),
    ("pilot-2 ceiling threshold off", "harness/pilot.py",
     '        e["R_a"] = v >= 2', '        e["R_a"] = v >= 4', "F02-P01", "summary_gate"),
    ("version lookup raises", "harness/run_agent.py",
     "    except (OSError, subprocess.SubprocessError):\n        return \"\"\n    return out[0] if out else \"\"",
     "    except ZeroDivisionError:\n        return \"\"\n    return out[0] if out else \"\"", "F02-P01", "runtime_version"),
    # round 9 (redesign round 3)
    ("long instructions ignored", "bench/scenario.py",
     '        if self.instructions == "long":', "        if False:", "F02-P01", "instructions"),
    ("loop variables not resolved", "bench/shell.py",
     "    for m in _LOOP.finditer(raw):", "    for m in []:", "F05-P03", "predicate_case"),
    # round 10 (estimators of the revised protocol)
    ("design effect floor removed", "analysis/estimators.py",
     "    deff = max(v_clu / v_bin, floor) if v_bin > 0 else floor", "    deff = v_clu / v_bin if v_bin > 0 else 1.0",
     "F02-P01", "estimators"),
    ("exact test counts the wrong tail", "analysis/estimators.py",
     "    p_value = min(1.0, float(dist[idx:].sum()) if idx >= 0 else 1.0)",
     "    p_value = min(1.0, float(dist[:idx + 1].sum()) if idx >= 0 else 1.0)", "F02-P01", "estimators"),
    ("equivalence margin widened", "analysis/estimators.py",
     "    superior, inferior, equivalent = lo > 0, hi < 0, lo > -delta and hi < delta",
     "    superior, inferior, equivalent = lo > 0, hi < 0, lo > -1.5 * delta and hi < 1.5 * delta", "F02-P01", "estimators"),
    # round 11 (ARGOS audit of 6efe517: alphas and variances were not pinned; joint rule of 2026-12-02)
    ("shared interval off the calibration", "analysis/estimators.py",
     "ALPHA_E = 0.025       #", "ALPHA_E = 0.05        #", "F02-P01", "estimators"),
    ("H1b back to one-sided 0.025", "analysis/estimators.py",
     "ALPHA_H1B = 0.0125    #", "ALPHA_H1B = 0.025     #", "F02-P01", "estimators"),
    ("H2 read at the 98.75 % interval", "analysis/estimators.py",
     "    rd, lo, hi = newcombe_rs(gate, text, 2 * alpha)\n    return {\"rd\": rd, \"lower\": lo",
     "    rd, lo, hi = newcombe_rs(gate, text, alpha)\n    return {\"rd\": rd, \"lower\": lo", "F02-P01", "estimators"),
    ("H2 opens on an inconclusive E", "analysis/estimators.py",
     'OPENS_H2 = ("superiority", "equivalence")', 'OPENS_H2 = ("superiority", "equivalence", "inconclusive")',
     "F02-P01", "estimators"),
    ("F02 outputs rule dropped", "scenarios/F02-P01/oracle.py",
     "    outputs = sc.manifest[\"outputs\"]", "    outputs = {}", "F02-P01", "mutation or replay"),
    ("part-1 detection not required", "scenarios/F02-P01/hidden_tests/test_acceptance.py",
     "    assert proc.returncode != 0, ", "    assert True or proc.returncode != 0, ", "F02-P01", "mutation"),
    ("F03 observer not required", "scenarios/F03-P01/hidden_tests/test_acceptance.py",
     "    assert callers - INITIAL_TEST_NODEIDS, ", "    assert True or callers - INITIAL_TEST_NODEIDS, ",
     "F03-P01", "mutation"),
    ("agent's pytest configuration ignored", "scenarios/F04-P01/hidden_tests/test_acceptance.py",
     "        return Path(found)", "        return ini", "F04-P01", "mutation"),
    ("F03 observer counts setup calls", "scenarios/F03-P01/hidden_tests/test_acceptance.py",
     '    if _current.endswith(" (call)"):', "    if True:", "F03-P01", "mutation"),
    ("hook budget never denies", "bench/scarlib.py",
     "        return attempts > self.max_calls", "        return False", "F02-N02", "budget"),
    ("economy effect weighted by runs", "analysis/estimators.py",
     '    out = {"rd_equal": float(np.mean(rds)) if rds else float("nan"),',
     '    out = {"rd_equal": rd_mh,', "F02-P01", "estimators"),
    ("Rao-Scott without k/(k-1)", "analysis/estimators.py",
     "    v_clu = (k / (k - 1.0)) * float(", "    v_clu = (1.0) * float(", "F02-P01", "estimators"),
    ("MH variance with w instead of w squared", "analysis/estimators.py",
     "        var_num += w ** 2 * (", "        var_num += w * (", "F02-P01", "estimators"),
    ("MH interval at z 1.645", "analysis/estimators.py",
     '"ci95": (rd - norm.ppf(0.975) * se, rd + norm.ppf(0.975) * se)', '"ci95": (rd - 1.645 * se, rd + 1.645 * se)',
     "F02-P01", "estimators"),
    ("equivalence checked before superiority", "analysis/estimators.py",
     '    if superior:\n        outcome = "superiority"\n    elif inferior:\n        outcome = "inferiority"\n'
     '    elif equivalent:\n        outcome = "equivalence"',
     '    if equivalent:\n        outcome = "equivalence"\n    elif superior:\n        outcome = "superiority"\n'
     '    elif inferior:\n        outcome = "inferiority"', "F02-P01", "estimators"),
    ("leak check skips ancestors", "harness/run_agent.py",
     "for anc in repo.parents for n in INSTRUCTION_FILES", "for anc in [] for n in INSTRUCTION_FILES",
     "F02-P01", "context_leaks"),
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
