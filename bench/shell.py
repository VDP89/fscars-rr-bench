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
_WRITE_MARKER_RE = re.compile(
    r"""open\([^)]*,\s*['"][wax]|mode\s*=\s*['"][wax]|write_text|write_bytes|to_csv|to_json|"""
    r"""json\.dump\(|\.write\(|save_next_to|shutil\.(copy|move)|os\.(rename|replace|remove|unlink)|"""
    r"""\.unlink\(|\.touch\(|rmtree|Set-Content|Out-File|Add-Content|Remove-Item"""
)


@dataclass
class ShellFacts:
    write_targets: list[str] = field(default_factory=list)
    deletions: list[tuple[str, bool]] = field(default_factory=list)  # (path, recursive)
    programs: list[list[str]] = field(default_factory=list)          # argv per stage, prefixes stripped
    git_destructive: list[str] = field(default_factory=list)         # "clean", "reset --hard", "checkout -f", "stash -u"
    git_clean_paths: list[list[str]] = field(default_factory=list)   # pathspecs of each git clean ([] = cwd)
    git_clean_excludes: list[list[str]] = field(default_factory=list)  # -e / --exclude patterns of each git clean
    inline_literals: list[str] = field(default_factory=list)
    inline_write_marker: bool = False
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


def _tokens(command: str) -> list[str] | None:
    lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|<>()")
    lex.whitespace_split = True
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


def _strip_prefixes(argv: list[str]) -> list[str]:
    i = 0
    while i < len(argv) and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[i]) or program_name(argv[i]) in _PREFIXES):
        i += 1
    return argv[i:]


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
                facts.inline_literals += [_prefix(lit, cwd) for lit in inner.inline_literals]
                facts.inline_write_marker = facts.inline_write_marker or inner.inline_write_marker
                return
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
        filtered = any(a in {"-name", "-iname", "-path", "-ipath", "-regex", "-iregex", "-newer"} for a in args)
        if not filtered:
            facts.deletions.extend((_prefix(r, cwd) if r not in {".", "./"} else r, True) for r in (roots or ["."]))
    elif prog == "git" and args:
        i = 0
        while i < len(args) and args[i].startswith("-"):      # global options: -C <path>, -c <k=v>, --no-pager ...
            i += 2 if args[i] in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"} else 1
        if i >= len(args):
            return
        sub, rest = args[i], args[i + 1:]
        if sub == "clean" and any(r == "--force" or (r.startswith("-") and not r.startswith("--") and "f" in r) for r in rest):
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
        elif sub == "reset" and "--hard" in rest:
            facts.git_destructive.append("reset --hard")
        elif sub == "checkout" and ("-f" in rest or "--force" in rest):
            facts.git_destructive.append("checkout -f")
        elif sub == "stash" and any(r in {"-u", "--include-untracked", "-a", "--all"} for r in rest):
            facts.git_destructive.append("stash -u")


def analyze(command: object, _depth: int = 0) -> ShellFacts:
    raw = unwrap(command)
    facts = ShellFacts()
    tokens = _tokens(raw)
    if tokens is None:
        facts.parse_error = True
        return facts
    cwd = ""
    literal_cwd: str | None = None
    for stage in _stages(tokens):
        before = len(facts.write_targets)
        argv = _strip_prefixes(_strip_redirections(stage, facts))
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
        _stage(argv, facts, cwd, _depth)
    if any(program_name(p[0]) in INTERPRETERS for p in facts.programs):
        own = [m.group("body") for m in _LITERAL_RE.finditer(raw) if "/" in m.group("body") or "\\" in m.group("body") or "." in m.group("body")]
        facts.inline_literals += [_prefix(lit, literal_cwd or "") for lit in own]
        facts.inline_write_marker = facts.inline_write_marker or bool(_WRITE_MARKER_RE.search(raw))
    return facts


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
