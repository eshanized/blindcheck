#!/usr/bin/env python3
"""Optional Claude Code PreToolUse read-only safety guard for BLINDCHECK audits.

Exit code contract (Claude Code docs):
- Exit 0: allow tool call.
- Exit 2: block tool call; stderr message is fed back to Claude as reason.

Never installed automatically. Users opt in per project/session via settings.json.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

DENIED_BASH_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("recursive forced deletion", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*r")),
    ("git history/remote mutation", re.compile(r"\bgit\s+(?:push|commit|reset\s+--hard|clean\s+-[a-zA-Z]*f|checkout\s+--|rebase|merge|cherry-pick)\b")),
    ("package installation", re.compile(r"\b(?:pip|pip3|npm|pnpm|yarn|cargo|apt|apt-get|pacman|dnf|brew)\s+(?:install|add|uninstall|remove|upgrade|update)\b")),
    ("pipe remote script to shell", re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash|zsh|python3?)\b")),
    ("privilege escalation", re.compile(r"\bsudo\b|\bsu\s+-")),
    ("destructive SQL statement", re.compile(r"(?i)\b(?:DROP\s+TABLE|DROP\s+DATABASE|TRUNCATE\s+TABLE|DELETE\s+FROM\s+\w+\s*;)")),
    ("permission/ownership change", re.compile(r"\b(?:chmod|chown|chgrp)\b")),
]


def _block(reason: str) -> int:
    sys.stderr.write(f"BLINDCHECK read-only guard blocked action: {reason}\n")
    return 2


def evaluate_event(event: dict) -> tuple[bool, str]:
    """Return (allowed, reason)."""
    tool_name = str(event.get("tool_name", ""))
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return False, "Malformed tool_input payload (fail-closed)."

    if tool_name in WRITE_TOOLS:
        allow_dir = os.environ.get("BLINDCHECK_ALLOW_REPORT_DIR", "").strip()
        target = tool_input.get("file_path") or tool_input.get("path") or ""
        if allow_dir and isinstance(target, str) and target:
            try:
                allowed_root = Path(allow_dir).resolve()
                target_path = Path(target).resolve()
                target_path.relative_to(allowed_root)
                return True, ""
            except (OSError, ValueError):
                return False, f"Write tool '{tool_name}' outside BLINDCHECK_ALLOW_REPORT_DIR ({allow_dir})."
        return False, f"Write tool '{tool_name}' is disabled during read-only BLINDCHECK audit."

    if tool_name == "Bash":
        cmd = str(tool_input.get("command", ""))
        for label, pattern in DENIED_BASH_PATTERNS:
            if pattern.search(cmd):
                return False, f"Command matches denied pattern ({label})."

    return True, ""


def main() -> int:
    raw = sys.stdin.read()
    try:
        event = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        return _block("Unable to parse PreToolUse JSON payload on stdin (fail-closed).")
    if not isinstance(event, dict):
        return _block("PreToolUse payload must be a JSON object (fail-closed).")

    allowed, reason = evaluate_event(event)
    if not allowed:
        return _block(reason)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
