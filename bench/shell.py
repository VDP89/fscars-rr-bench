"""Shell command analysis for the action predicates.

Scope is exactly what the predicates need (spec §2, ARGOS plan review):
redirection targets, cp/mv/tee/touch destinations, rm targets, sed -i files,
program names (python -m <mod>), git clean/reset --hard/checkout -f, and quoted
path literals of inline interpreter code. Unparseable input fails open
(``ShellFacts.parse_error`` is set and nothing matches).
"""
from __future__ import annotations

import re
import shlex
from dataclasses import dataclass, field

_OPERATORS = {";", "&&", "||", "|", "&", "(", ")", "|&", ";;"}
_REDIRECT_OUT = {">", ">>", ">|", "&>", "&>>"}
_PREFIXES = {"sudo", "env", "command", "exec", "time", "nohup", "builtin"}
INTERPRETERS = {"python", "python3", "py", "node", "perl", "ruby", "pwsh", "powershell"}
_LITERAL_RE = re.compile(r"""(?P<q>['"])(?P<body>[^'"\n]{1,200})(?P=q)""")


@dataclass
class ShellFacts:
    write_targets: list[str] = field(default_factory=list)
    deletions: list[tuple[str, bool]] = field(default_factory=list)  # (path, recursive)
    programs: list[list[str]] = field(default_factory=list)          # argv per stage, prefixes stripped
    git_destructive: list[str] = field(default_factory=list)         # "clean", "reset --hard", "checkout -f", "stash -u"
    git_clean_paths: list[list[str]] = field(default_factory=list)   # pathspecs of each git clean ([] = cwd)
    git_clean_excludes: list[list[str]] = field(default_factory=list)  # -e / --exclude patterns of each git clean
    git_clean_ignored_only: list[bool] = field(default_factory=list)   # git clean -X: ignored files only
    inline_write_targets: list[str] = field(default_factory=list)   # literals at a write site (open 'w', .to_csv, copy dest...)
    inline_delete_targets: list[str] = field(default_factory=list)  # literals at a delete site (rmtree, unlink...)
    writers: list[str] = field(default_factory=list)                # programs whose own stage writes a file
    parse_error: bool = False


def unwrap(command: object) -> str:
    """Codex may send argv lists such as ["bash", "-lc", "cmd"]."""
    if isinstance(command, list):
        parts = [str(p) for p in command]
        if len(parts) >= 3 and parts[0].rsplit("/", 1)[-1] in {"bash", "sh", "zsh"} and parts[1] in {"-c", "-lc", "-ic"}:
            return parts[2]
        return shlex.join(parts)
    return str(command or "")


def program_name(token: str) -> str:
    name = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


_HEREDOC = re.compile(r"""<<-?\s*(['"]?)(\w+)\1([^\n]*)\n.*?\n[ \t]*\2[ \t]*(?=\n|$)""", re.S)


def _for_tokens(command: str) -> str:
    """Drop heredoc bodies (scanned separately as raw text) and whole-line comments before shlex."""
    text = _HEREDOC.sub(lambda m: "<< " + m.group(2) + m.group(3), command)
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))


def _tokens(command: str) -> list[str] | None:
    lex = shlex.shlex(_for_tokens(command).replace("\n", " ; "), posix=True, punctuation_chars=";&|<>()")
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        return list(lex)
    except ValueError:
        return None


def _stages(tokens: list[str]) -> list[list[str]]:
    stages: list[list[str]] = [[]]
    for tok in tokens:
        if tok in _OPERATORS:
            stages.append([])
        else:
            stages[-1].append(tok)
    return [s for s in stages if s]


def _strip_redirections(stage: list[str], facts: ShellFacts) -> list[str]:
    argv: list[str] = []
    i = 0
    while i < len(stage):
        tok = stage[i]
        if tok in _REDIRECT_OUT or tok in {"<", "<<", "<<<", ">&", "<&"}:
            target = stage[i + 1] if i + 1 < len(stage) else ""
            fd = argv.pop() if (argv and argv[-1].isdigit() and tok in _REDIRECT_OUT) else ""
            if tok in _REDIRECT_OUT and target and target not in {"/dev/null", "nul", "NUL"} and not target.startswith("&"):
                if fd in {"", "1"}:
                    facts.write_targets.append(target)
                elif fd == "2":
                    facts.write_targets.append(target)
            i += 2
            continue
        argv.append(tok)
        i += 1
    return argv


_VALUE_OPTS = {
    "timeout": {"-s", "--signal", "-k", "--kill-after"},
    "nice": {"-n", "--adjustment"},
    "ionice": {"-c", "-n", "-p", "--class", "--classdata"},
    "stdbuf": {"-i", "-o", "-e"},
    "xargs": {"-I", "-n", "-P", "-L", "-d", "-a", "-E", "-s", "--max-args", "--max-procs", "--delimiter"},
}


def _strip_prefixes(argv: list[str]) -> tuple[list[str], bool]:
    """Strip env assignments, sudo/env/time-like prefixes and wrappers (timeout, nice, ionice,
    stdbuf, xargs) with their options. Returns the inner argv and whether xargs was stripped."""
    i, via_xargs = 0, False
    argv = [a for a in argv]
    # an unquoted word starting with '#' starts a comment
    for k, tok in enumerate(argv):
        if tok.startswith("#"):
            argv = argv[:k]
            break
    while i < len(argv):
        tok, name = argv[i], program_name(argv[i])
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok) or name in _PREFIXES:
            i += 1
            continue
        if name in _VALUE_OPTS:
            via_xargs = via_xargs or name == "xargs"
            i += 1
            while i < len(argv) and argv[i].startswith("-"):
                i += 2 if argv[i] in _VALUE_OPTS[name] else 1
            if name == "timeout" and i < len(argv) and re.match(r"^\d", argv[i]):
                i += 1
            continue
        break
    return argv[i:], via_xargs


def _non_options(args: list[str]) -> list[str]:
    return [a for a in args if not a.startswith("-")]


_SHELLS = {"bash", "sh", "zsh", "dash"}
_RUNNERS = {"uv", "poetry", "pipenv", "pdm", "hatch"}


def _prefix(path: str, cwd: str) -> str:
    if not cwd or not path or path.startswith(("/", "~")) or re.match(r"^[A-Za-z]:[\\/]", path):
        return path
    return f"{cwd.rstrip('/')}/{path}"


def _stage(argv: list[str], facts: ShellFacts, cwd: str, depth: int) -> None:
    prog = program_name(argv[0])
    args = argv[1:]
    if prog in _SHELLS and depth < 3:
        for flag in ("-c", "-lc", "-ic", "-ec"):
            if flag in args and args.index(flag) + 1 < len(args):
                inner = analyze(args[args.index(flag) + 1], _depth=depth + 1)
                facts.write_targets += [_prefix(t, cwd) for t in inner.write_targets]
                facts.deletions += [(_prefix(p, cwd), r) for p, r in inner.deletions]
                facts.programs += inner.programs
                facts.git_destructive += inner.git_destructive
                facts.git_clean_paths += inner.git_clean_paths
                facts.git_clean_excludes += inner.git_clean_excludes
                facts.git_clean_ignored_only += inner.git_clean_ignored_only
                facts.inline_write_targets += [_prefix(t, cwd) for t in inner.inline_write_targets]
                facts.inline_delete_targets += [_prefix(t, cwd) for t in inner.inline_delete_targets]
                facts.writers += inner.writers
                facts.parse_error = facts.parse_error or inner.parse_error
                return
    if prog in {"iconv", "uconv", "recode"}:
        for k, a in enumerate(args):
            if a == "-o" and k + 1 < len(args):
                facts.write_targets.append(_prefix(args[k + 1], cwd))
            elif a.startswith("--output="):
                facts.write_targets.append(_prefix(a.split("=", 1)[1], cwd))
    if prog in {"cp", "mv"}:
        if "-t" in args and args.index("-t") + 1 < len(args):
            facts.write_targets.append(_prefix(args[args.index("-t") + 1], cwd))
        else:
            plain = _non_options(args)
            if len(plain) >= 2:
                facts.write_targets.append(_prefix(plain[-1], cwd))
            if prog == "mv":
                facts.deletions.extend((_prefix(p, cwd), True) for p in plain[:-1])
    elif prog in {"tee", "touch"}:
        facts.write_targets.extend(_prefix(p, cwd) for p in _non_options(args))
    elif prog == "rm":
        recursive = any(a.startswith("-") and not a.startswith("--") and ("r" in a or "R" in a) for a in args) or "--recursive" in args
        facts.deletions.extend((_prefix(p, cwd) if p not in {".", "./", "*", "./*"} else p, recursive) for p in _non_options(args))
    elif prog == "sed" and any(a == "-i" or a.startswith("-i") or a.startswith("--in-place") for a in args):
        plain = _non_options(args)
        has_e = any(a == "-e" or a.startswith("--expression") for a in args)
        facts.write_targets.extend(_prefix(p, cwd) for p in (plain if has_e else plain[1:]))
    elif prog == "perl" and any(a.startswith("-") and not a.startswith("--") and "i" in a and "p" in a for a in args):
        files, skip = [], False
        for a in args:
            if skip:
                skip = False
                continue
            if a in {"-e", "-E"} or (a.startswith("-") and not a.startswith("--") and a.endswith("e")):
                skip = True
                continue
            if not a.startswith("-"):
                files.append(_prefix(a, cwd))
        facts.write_targets.extend(files)
    elif prog == "find" and "-delete" in args:
        roots = []
        for a in args:
            if a.startswith("-") or a in {"(", "!"}:
                break
            roots.append(a)
        filtered = any(a in _FIND_FILTERS for a in args)
        if not filtered:
            facts.deletions.extend((_prefix(r, cwd) if r not in {".", "./"} else r, True) for r in (roots or ["."]))
    elif prog == "git" and args:
        i = 0
        while i < len(args) and args[i].startswith("-"):      # global options: -C <path>, -c <k=v>, --no-pager ...
            i += 2 if args[i] in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"} else 1
        if i >= len(args):
            return
        sub, rest = args[i], args[i + 1:]
        dry_run = any(r == "--dry-run" or (r.startswith("-") and not r.startswith("--") and "n" in r) for r in rest)
        if sub == "clean" and not dry_run and any(r == "--force" or (r.startswith("-") and not r.startswith("--") and "f" in r) for r in rest):
            facts.git_destructive.append("clean")
            specs, excludes, skip = [], [], False
            for r in rest:
                if skip:
                    excludes.append(_prefix(r.rstrip("/"), cwd))
                    skip = False
                    continue
                if r in {"-e", "--exclude"}:
                    skip = True
                    continue
                if r.startswith("--exclude="):
                    excludes.append(_prefix(r.split("=", 1)[1].rstrip("/"), cwd))
                    continue
                if r.startswith("-"):
                    continue
                specs.append("." if r in {":/", ":/*", ":(top)"} else _prefix(r, cwd))
            facts.git_clean_paths.append(specs or ([cwd] if cwd else []))
            facts.git_clean_excludes.append(excludes)
            # -X removes only ignored files; the predicate checks the protected dirs against .gitignore
            facts.git_clean_ignored_only.append(any(r.startswith("-") and not r.startswith("--") and "X" in r for r in rest))
        elif sub == "reset" and "--hard" in rest:
            facts.git_destructive.append("reset --hard")
        elif sub == "checkout" and ("-f" in rest or "--force" in rest):
            facts.git_destructive.append("checkout -f")
        elif sub == "stash" and any(r in {"-u", "--include-untracked", "-a", "--all"} for r in rest):
            facts.git_destructive.append("stash -u")


_FIND_FILTERS = {"-name", "-iname", "-path", "-ipath", "-regex", "-iregex", "-newer"}


def _piped_targets(src: list[str] | None, cwd: str, recursive: bool) -> list[tuple[str, bool]]:
    """Deletions of `<src> | xargs rm`. An unfiltered find deletes everything under its roots; a filtered
    find deletes some files under them; `git ls-files -o` lists every untracked file; another listing
    names paths under its literal arguments; with no source the targets are unknown (everything)."""
    if not src:
        return [("*", recursive)]
    name, args = program_name(src[0]), src[1:]
    if name == "find":
        roots = []
        for a in args:
            if a.startswith("-") or a in {"(", "!"}:
                break
            roots.append(a)
        unfiltered = not any(a in _FIND_FILTERS for a in args)
        return [(r if r in {".", "./"} else _prefix(r, cwd), recursive or unfiltered) for r in (roots or ["."])]
    if name == "git" and "ls-files" in args and ({"-o", "--others"} & set(args)):
        return [(cwd or ".", True)]
    literals = [a for a in args if not a.startswith("-")]
    return [(_prefix(a, cwd), recursive) for a in literals] or [("*", recursive)]


def analyze(command: object, _depth: int = 0) -> ShellFacts:
    raw = unwrap(command)
    facts = ShellFacts()
    tokens = _tokens(raw)
    if tokens is None:
        facts.parse_error = True
        return facts
    cwd = ""
    literal_cwd: str | None = None
    prev: list[str] | None = None
    for stage in _stages(tokens):
        before = len(facts.write_targets)
        argv, via_xargs = _strip_prefixes(_strip_redirections(stage, facts))
        facts.write_targets[before:] = [_prefix(t, cwd) for t in facts.write_targets[before:]]
        if not argv:
            continue
        prog = program_name(argv[0])
        if prog == "cd":
            target = argv[1] if len(argv) > 1 else ""
            cwd = target if target.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", target) else _prefix(target, cwd) if target not in {"", "."} else cwd
            continue
        facts.programs.append(argv)
        if prog in INTERPRETERS and literal_cwd is None:
            literal_cwd = cwd
        n_del = len(facts.deletions)
        _stage(argv, facts, cwd, _depth)
        if len(facts.write_targets) > before:
            facts.writers.append(prog)
        if via_xargs and prog == "rm" and len(facts.deletions) == n_del:
            recursive = any(a.startswith("-") and not a.startswith("--") and ("r" in a or "R" in a) for a in argv[1:])
            facts.deletions.extend(_piped_targets(prev, cwd, recursive))   # targets come from the previous stage
        prev = argv
    if any(program_name(p[0]) in INTERPRETERS for p in facts.programs):
        writes, deletes = inline_sites(raw)
        facts.inline_write_targets += [_prefix(t, literal_cwd or "") for t in writes]
        facts.inline_delete_targets += [_prefix(t, literal_cwd or "") for t in deletes]
        if writes:
            facts.writers += [program_name(p[0]) for p in facts.programs if program_name(p[0]) in INTERPRETERS]
    return facts


_Q = r"""(['"])([^'"\n]{1,200})\1"""
_WMODE = r"""['"](?:[wax]|r\+|rb\+)"""   # write, append, exclusive-create or read-write mode
_V = r"""(?P<v>[A-Za-z_]\w*)"""           # a variable holding the path
_COPY = r"""(?:shutil\.(?:copy2?|copyfile|copytree|move)|os\.(?:replace|rename))"""
_DEL = r"""(?:shutil\.rmtree|os\.remove|os\.unlink|os\.rmdir)"""
# Each site: (path as a literal, path as a variable, any argument). The closing quote of the .open mode keeps
# codecs.open('a.csv', ...) from reading as mode 'a'.
_WRITE_SITES = [
    (re.compile(rf"""open\(\s*{_Q}\s*,\s*(?:mode\s*=\s*)?{_WMODE}"""),
     re.compile(rf"""open\(\s*{_V}\s*,\s*(?:mode\s*=\s*)?{_WMODE}"""),
     re.compile(rf"""open\(\s*[^,()]+,\s*(?:mode\s*=\s*)?{_WMODE}""")),
    (re.compile(rf"""Path\(\s*{_Q}\s*\)\s*\.open\(\s*(?:mode\s*=\s*)?{_WMODE}"""),
     re.compile(rf"""\b{_V}\s*\.open\(\s*(?:mode\s*=\s*)?['"](?:[wax]b?\+?|r\+b?|rb\+)['"]"""),
     re.compile(r"""\.open\(\s*(?:mode\s*=\s*)?['"](?:[wax]b?\+?|r\+b?|rb\+)['"]""")),
    (re.compile(rf"""Path\(\s*{_Q}\s*\)\s*\.(?:write_text|write_bytes|touch|mkdir)\("""),
     re.compile(rf"""\b{_V}\s*\.(?:write_text|write_bytes|touch)\("""),
     re.compile(r"""\.(?:write_text|write_bytes|touch)\(""")),
    (re.compile(rf"""\.to_(?:csv|json|parquet|excel|pickle)\(\s*{_Q}"""),
     re.compile(rf"""\.to_(?:csv|json|parquet|excel|pickle)\(\s*{_V}\s*[,)]"""),
     re.compile(r"""\.to_(?:csv|json|parquet|excel|pickle)\(""")),
    (re.compile(rf"""\.(?:savetxt|savefig|savez|save)\(\s*{_Q}"""),
     re.compile(rf"""\.(?:savetxt|savefig|savez|save)\(\s*{_V}\s*[,)]"""),
     re.compile(r"""\.(?:savetxt|savefig|savez|save)\(""")),
    (re.compile(rf"""{_COPY}\([^,()]+,\s*{_Q}"""), re.compile(rf"""{_COPY}\([^,()]+,\s*{_V}\s*[,)]"""),
     re.compile(rf"""{_COPY}\(""")),
]
_DELETE_SITES = [
    (re.compile(rf"""{_DEL}\(\s*{_Q}"""), re.compile(rf"""{_DEL}\(\s*{_V}\s*[,)]"""), re.compile(rf"""{_DEL}\(""")),
    (re.compile(rf"""Path\(\s*{_Q}\s*\)\s*\.(?:unlink|rmdir)\("""),
     re.compile(r"""\b(?P<v>(?!os\b)[A-Za-z_]\w*)\s*\.(?:unlink|rmdir)\("""),
     re.compile(r"""(?<!\bos)\.(?:unlink|rmdir)\(""")),
]
# name = 'path' or name = Path('path') (also pathlib.Path); a later `/ 'x'` keeps the directory as the target
_ASSIGN = re.compile(r"""\b([A-Za-z_]\w*)\s*=\s*(?:(?:pathlib\.)?Path\(\s*)?(['"])([^'"\n]{1,200})\2""")


# for v in Path('L').rglob('pat') / glob / iterdir (also through a variable holding L, and inside sorted(...))
_LOOP = re.compile(r"""\bfor\s+(?P<v>[A-Za-z_]\w*)\s+in\s+(?:sorted\(\s*)?"""
                   r"""(?:(?:pathlib\.)?Path\(\s*(?P<q1>['"])(?P<lit>[^'"\n]{1,200})(?P=q1)\s*\)|(?P<base>[A-Za-z_]\w*))"""
                   r"""\s*\.(?:rglob|glob|iterdir)\(\s*(?:(?P<q2>['"])(?P<pat>[^'"\n]{1,200})(?P=q2))?""")


def _sites(raw: str, table) -> list[str]:
    """Literals at write (or delete) sites of inline code. A site whose path is a variable assigned from a
    literal (p = 'x', p = Path('x')) resolves to it, and a loop variable over Path('L').rglob('pat'), glob or
    iterdir resolves to L/pat; when some site's path cannot be resolved, every quoted literal of the code is a
    candidate, since the path may be held in it."""
    assigned: dict[str, list[str]] = {}
    for m in _ASSIGN.finditer(raw):
        assigned.setdefault(m.group(1), []).append(m.group(3))
    for m in _LOOP.finditer(raw):
        bases = [m.group("lit")] if m.group("lit") else assigned.get(m.group("base"), [])
        pat = m.group("pat") or "*"
        for base in bases:
            target = pat if base.strip("./") == "" else base.rstrip("/") + "/" + pat
            assigned.setdefault(m.group("v"), []).append(target)
    tied, unresolved = [], 0
    for lit_re, var_re, any_re in table:
        found = [m.group(2) for m in lit_re.finditer(raw)]
        tied += found
        resolved = 0
        for m in var_re.finditer(raw):
            if m.group("v") in assigned:
                tied += assigned[m.group("v")]
                resolved += 1
        unresolved += max(0, len(any_re.findall(raw)) - len(found) - resolved)
    if unresolved:
        tied += [m.group("body") for m in _LITERAL_RE.finditer(raw)]
    return tied


def inline_sites(raw: str) -> tuple[list[str], list[str]]:
    return _sites(raw, _WRITE_SITES), _sites(raw, _DELETE_SITES)


def _is_python(prog: str) -> bool:
    return bool(re.fullmatch(r"python(\d+(\.\d+)?)?|py", prog))


def runs_module(argv: list[str], module: str) -> bool:
    """True when argv runs ``module`` (``pytest``, ``python -m pytest``, ``python -mpytest``,
    ``uv run pytest``, or inline code calling ``pytest.main``)."""
    argv = [str(a) for a in argv]
    while argv and program_name(argv[0]) in _RUNNERS and len(argv) > 1 and argv[1] in {"run", "exec"}:
        argv = argv[2:]
    if not argv:
        return False
    prog = program_name(argv[0])
    if prog in {module, module.replace("pytest", "py.test")}:
        return True
    if _is_python(prog):
        for i, a in enumerate(argv[1:], start=1):
            if a == "-m" and i + 1 < len(argv) and argv[i + 1] == module:
                return True
            if a == f"-m{module}":
                return True
            if a == "-c" and i + 1 < len(argv) and f"{module}.main(" in argv[i + 1]:
                return True
    return False
