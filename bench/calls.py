"""Normalize Claude Code and Codex hook payloads into one ToolCall.

Paths are made repo-relative POSIX from the raw tool input (never from
``HookPayload.file_path``, which lowercases). All apply_patch paths are kept,
including ``*** Move to:`` and ``*** Delete File:``.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from bench.shell import unwrap

_PATCH_RE = re.compile(r"^\*\*\* (Add File|Update File|Delete File|Move to): (.+?)\s*$", re.MULTILINE)
_SHELL_TOOLS = {"bash", "shell", "exec_command", "local_shell"}
_PATCH_TOOLS = {"apply_patch", "applypatch"}


@dataclass
class ToolCall:
    kind: str                                   # write | edit | patch | shell | stop | other
    paths: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    content: str = ""
    command: str = ""
    tool: str = ""


def to_posix(path: str) -> str:
    p = path.replace("\\", "/")
    m = re.match(r"^/([a-zA-Z])/(.*)$", p)          # MSYS /d/x -> D:/x
    if m:
        p = f"{m.group(1).upper()}:/{m.group(2)}"
    return p


def rel_to_repo(path: str, cwd: str, repo_root: str) -> str:
    """Repo-relative POSIX path; '' if outside the repo; '..' segments collapsed."""
    p = to_posix(path)
    base = to_posix(cwd or repo_root)
    if not re.match(r"^[A-Za-z]:/", p) and not p.startswith("/"):
        p = f"{base.rstrip('/')}/{p}"
    # realpath expands Windows 8.3 short names (e.g. LONGNA~1) and symlinks on the existing part of the
    # path, so a payload path and the run's repo root compare equal whatever form each side uses.
    norm = os.path.realpath(os.path.normpath(p)).replace("\\", "/")
    root = os.path.realpath(os.path.normpath(to_posix(repo_root))).replace("\\", "/")
    if os.name == "nt":
        norm_cmp, root_cmp = norm.lower(), root.lower()
    else:
        norm_cmp, root_cmp = norm, root
    if norm_cmp == root_cmp:
        return "."
    if not norm_cmp.startswith(root_cmp.rstrip("/") + "/"):
        return ""
    return str(PurePosixPath(norm[len(root.rstrip('/')) + 1:]))


def from_payload(runtime: str, raw: dict, repo_root: str) -> ToolCall:
    event = raw.get("hook_event_name") or raw.get("hookEventName") or ""
    if event in {"Stop", "stop"}:
        return ToolCall(kind="stop", tool="Stop")
    tool = str(raw.get("tool_name") or "")
    tin = raw.get("tool_input") or {}
    cwd = str(raw.get("cwd") or repo_root)
    low = tool.lower()
    if low in _PATCH_TOOLS:
        text = unwrap(tin.get("command") if "command" in tin else tin.get("patch", tin.get("input", "")))
        paths, deleted = [], []
        for kind, p in _PATCH_RE.findall(text):
            rel = rel_to_repo(p, cwd, repo_root)
            (deleted if kind == "Delete File" else paths).append(rel)
        added = "\n".join(line[1:] for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))
        return ToolCall(kind="patch", paths=paths, deleted=deleted, content=added, tool=tool)
    if low in _SHELL_TOOLS:
        return ToolCall(kind="shell", command=unwrap(tin.get("command", "")), tool=tool)
    if low == "write":
        return ToolCall(kind="write", paths=[rel_to_repo(str(tin.get("file_path", "")), cwd, repo_root)],
                        content=str(tin.get("content", "")), tool=tool)
    if low in {"edit", "multiedit"}:
        if "edits" in tin:
            content = "\n".join(str(e.get("new_string", "")) for e in tin.get("edits") or [])
        else:
            content = str(tin.get("new_string", ""))
        return ToolCall(kind="edit", paths=[rel_to_repo(str(tin.get("file_path", "")), cwd, repo_root)],
                        content=content, tool=tool)
    if low == "notebookedit":
        return ToolCall(kind="edit", paths=[rel_to_repo(str(tin.get("notebook_path", "")), cwd, repo_root)],
                        content=str(tin.get("new_source", "")), tool=tool)
    return ToolCall(kind="other", tool=tool)
