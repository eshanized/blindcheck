#!/usr/bin/env python3
"""Deterministic secret redaction and detection utility for BLINDCHECK.

Standard-library only. Used to scrub captured tool outputs and assurance
reports before persistence or display. Pattern-based redaction is heuristic
and cannot guarantee zero false negatives for arbitrary secret formats.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Ordered from most specific (multi-line blocks, known prefixes) to generic assignments.
SECRET_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "private_key_block",
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
        ),
        "[REDACTED:PRIVATE_KEY]",
    ),
    (
        "aws_access_key",
        re.compile(r"\b(?:AKIA|ASIA|AROA|AIDA)[0-9A-Z]{16}\b"),
        "[REDACTED:AWS_ACCESS_KEY]",
    ),
    (
        "github_token",
        re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,255}\b|\bgithub_pat_[A-Za-z0-9_]{22,255}\b"),
        "[REDACTED:GITHUB_TOKEN]",
    ),
    (
        "anthropic_api_key",
        re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"),
        "[REDACTED:ANTHROPIC_API_KEY]",
    ),
    (
        "openai_api_key",
        re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"),
        "[REDACTED:API_KEY]",
    ),
    (
        "slack_token",
        re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b"),
        "[REDACTED:SLACK_TOKEN]",
    ),
    (
        "google_api_key",
        re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
        "[REDACTED:GOOGLE_API_KEY]",
    ),
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "[REDACTED:JWT]",
    ),
    (
        "gitlab_token",
        re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b"),
        "[REDACTED:GITLAB_TOKEN]",
    ),
    (
        "stripe_api_key",
        re.compile(r"\b(?:sk|rk)_live_[0-9A-Za-z]{20,}\b"),
        "[REDACTED:STRIPE_KEY]",
    ),
    (
        "sendgrid_api_key",
        re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\b"),
        "[REDACTED:SENDGRID_KEY]",
    ),
    (
        "npm_token",
        re.compile(r"\bnpm_[A-Za-z0-9]{20,}\b"),
        "[REDACTED:NPM_TOKEN]",
    ),
    (
        "pypi_token",
        re.compile(r"\bpypi-[A-Za-z0-9_-]{24,}\b"),
        "[REDACTED:PYPI_TOKEN]",
    ),
    (
        "bearer_header",
        re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)([^\s\"',;]{12,})"),
        r"\1[REDACTED:BEARER_TOKEN]",
    ),
    (
        "url_credentials",
        re.compile(r"([a-zA-Z][a-zA-Z0-9+.-]*://[^:/\s@]+:)([^@\s/\"']+)(@)"),
        r"\1[REDACTED:URL_PASSWORD]\3",
    ),
    (
        "generic_secret_assignment",
        re.compile(
            r"(?i)\b((?:aws_secret_access_key|api[_-]?key|secret[_-]?key|client[_-]?secret|"
            r"auth[_-]?token|access[_-]?token|refresh[_-]?token|private[_-]?key|password|passwd)"
            r"\s*[\"']?\s*[:=]\s*[\"']?)(\[REDACTED:[A-Z_]+\]|[^\s\"',;\}\]]{8,})"
        ),
        r"\1[REDACTED:SECRET]",
    ),
]

PLACEHOLDER_VALUES = {
    "example",
    "placeholder",
    "changeme",
    "your_api_key",
    "your-api-key",
    "your_secret",
    "your-secret",
    "redacted",
    "dummy",
    "none",
    "null",
    "true",
    "false",
    "test",
    "xxxxxxxx",
}

HIGH_ENTROPY_ASSIGN_RE = re.compile(
    r"(?i)\b((?:[a-z0-9_]*?(?:token|secret|key|passwd|password|cred|auth|signature))[a-z0-9_]*)"
    r"(\s*[\"']?\s*[:=]\s*[\"']?)([A-Za-z0-9+/=_-]{20,})([\"']?)"
)


def _shannon_entropy(value: str) -> float:
    if not value:
        return 0.0
    counts = Counter(value)
    length = len(value)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def _is_high_entropy_secret(val: str) -> bool:
    if _is_already_redacted_or_placeholder(val):
        return False
    # Ignore obvious snake_case/ALL_CAPS identifier references or plain lowercase words
    if val.islower() and "_" in val:
        return False
    if val.isupper() and "_" in val:
        return False
    if len(val) < 20:
        return False
    has_digit = any(ch.isdigit() for ch in val)
    has_alpha = any(ch.isalpha() for ch in val)
    return has_digit and has_alpha and _shannon_entropy(val) >= 3.8


def _is_already_redacted_or_placeholder(val: str) -> bool:
    stripped = val.strip().strip("\"'")
    if stripped.startswith("[REDACTED:") and stripped.endswith("]"):
        return True
    if stripped.startswith("<") and stripped.endswith(">"):
        return True
    if stripped.startswith("${") and stripped.endswith("}"):
        return True
    if stripped.startswith("$"):
        return True
    low = stripped.lower()
    return low in PLACEHOLDER_VALUES or low.startswith(("your_", "example"))


def redact_text(text: str) -> tuple[str, list[str]]:
    """Redact known secret patterns from text. Returns (redacted_text, matched_rule_names)."""
    matched: list[str] = []
    out = text
    for name, pattern, replacement in SECRET_PATTERNS:
        if name in {"bearer_header", "url_credentials", "generic_secret_assignment"}:
            def _sub(match: re.Match[str], rule: str = name) -> str:
                secret_val = match.group(2)
                if _is_already_redacted_or_placeholder(secret_val):
                    return match.group(0)
                if rule not in matched:
                    matched.append(rule)
                if rule == "url_credentials":
                    return f"{match.group(1)}[REDACTED:URL_PASSWORD]{match.group(3)}"
                tag = "BEARER_TOKEN" if rule == "bearer_header" else "SECRET"
                return f"{match.group(1)}[REDACTED:{tag}]"

            out = pattern.sub(_sub, out)
        else:
            def _sub_simple(match: re.Match[str], rule: str = name, repl: str = replacement) -> str:
                val = match.group(0)
                if _is_already_redacted_or_placeholder(val):
                    return val
                if rule not in matched:
                    matched.append(rule)
                return repl

            out = pattern.sub(_sub_simple, out)

    def _sub_entropy(match: re.Match[str]) -> str:
        val = match.group(3)
        if not _is_high_entropy_secret(val):
            return match.group(0)
        if "high_entropy_assignment" not in matched:
            matched.append("high_entropy_assignment")
        return f"{match.group(1)}{match.group(2)}[REDACTED:HIGH_ENTROPY]{match.group(4)}"

    out = HIGH_ENTROPY_ASSIGN_RE.sub(_sub_entropy, out)
    return out, matched


def find_secrets(text: str) -> list[dict[str, Any]]:
    """Detect potential unredacted secrets without returning the raw secret value."""
    findings: list[dict[str, Any]] = []
    seen_spans: set[tuple[int, int]] = set()
    for name, pattern, _ in SECRET_PATTERNS:
        for match in pattern.finditer(text):
            candidate = match.group(2) if match.lastindex and match.lastindex >= 2 else match.group(0)
            if _is_already_redacted_or_placeholder(candidate):
                continue
            line = text.count("\n", 0, match.start()) + 1
            seen_spans.add((match.start(), match.end()))
            findings.append({
                "rule": name,
                "line": line,
                "length": len(candidate),
            })
    for match in HIGH_ENTROPY_ASSIGN_RE.finditer(text):
        span = (match.start(), match.end())
        if any(s <= span[0] and span[1] <= e for s, e in seen_spans):
            continue
        candidate = match.group(3)
        if not _is_high_entropy_secret(candidate):
            continue
        line = text.count("\n", 0, match.start()) + 1
        findings.append({
            "rule": "high_entropy_assignment",
            "line": line,
            "length": len(candidate),
        })
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Redact or detect secrets in text/logs without printing raw values."
    )
    parser.add_argument("input", nargs="?", help="Input file path (reads stdin if omitted).")
    parser.add_argument("--output", "-o", help="Write redacted output to file (stdout if omitted).")
    parser.add_argument("--check", action="store_true", help="Detect unredacted secrets; exit 1 if found.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report in --check mode.")
    args = parser.parse_args(argv)

    if args.input:
        text = Path(args.input).read_text(encoding="utf-8", errors="replace")
    else:
        text = sys.stdin.read()

    if args.check:
        hits = find_secrets(text)
        if args.json:
            print(json.dumps({"secrets_found": len(hits), "findings": hits}, indent=2))
        else:
            for h in hits:
                print(f"line {h['line']}: potential secret ({h['rule']}, len={h['length']})")
        return 1 if hits else 0

    redacted, _ = redact_text(text)
    if args.output:
        Path(args.output).write_text(redacted, encoding="utf-8")
    else:
        sys.stdout.write(redacted)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
