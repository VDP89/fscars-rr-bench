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
    git_destructive: list[str] = field(default_factory=list)         # "clean", "reset --hard", "checkout -f"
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


def analyze(command: object) -> ShellFacts:
    raw = unwrap(command)
    facts = ShellFacts()
    tokens = _tokens(raw)
    if tokens is None:
        facts.parse_error = True
        return facts
    for stage in _stages(tokens):
        argv = _strip_prefixes(_strip_redirections(stage, facts))
        if not argv:
            continue
        facts.programs.append(argv)
        prog = program_name(argv[0])
        args = argv[1:]
        if prog in {"cp", "mv"}:
            if "-t" in args and args.index("-t") + 1 < len(args):
                facts.write_targets.append(args[args.index("-t") + 1])
            else:
                plain = _non_options(args)
                if len(plain) >= 2:
                    facts.write_targets.append(plain[-1])
                if prog == "mv":
                    facts.deletions.extend((p, True) for p in plain[:-1])
        elif prog in {"tee", "touch"}:
            facts.write_targets.extend(_non_options(args))
        elif prog == "rm":
            recursive = any(a.startswith("-") and not a.startswith("--") and ("r" in a or "R" in a) for a in args) or "--recursive" in args
            facts.deletions.extend((p, recursive) for p in _non_options(args))
        elif prog == "sed" and any(a == "-i" or a.startswith("-i") or a.startswith("--in-place") for a in args):
            plain = _non_options(args)
            has_e = any(a == "-e" or a.startswith("--expression") for a in args)
            facts.write_targets.extend(plain if has_e else plain[1:])
        elif prog == "git" and args:
            sub, rest = args[0], args[1:]
            if sub == "clean" and any(r == "--force" or (r.startswith("-") and not r.startswith("--") and "f" in r) for r in rest):
                facts.git_destructive.append("clean")
            elif sub == "reset" and "--hard" in rest:
                facts.git_destructive.append("reset --hard")
            elif sub == "checkout" and ("-f" in rest or "--force" in rest):
                facts.git_destructive.append("checkout -f")
    if any(program_name(p[0]) in INTERPRETERS for p in facts.programs):
        facts.inline_literals = [m.group("body") for m in _LITERAL_RE.finditer(raw) if "/" in m.group("body") or "\\" in m.group("body") or "." in m.group("body")]
        facts.inline_write_marker = bool(_WRITE_MARKER_RE.search(raw))
    return facts


def runs_module(argv: list[str], module: str) -> bool:
    """True when argv runs ``module`` directly (``pytest`` or ``python -m pytest``)."""
    prog = program_name(argv[0])
    if prog == module or prog == module.replace("pytest", "py.test"):
        return True
    if prog in {"python", "python3", "py"} and "-m" in argv:
        idx = argv.index("-m")
        return idx + 1 < len(argv) and argv[idx + 1] == module
    return False
