#!/usr/bin/env python3
"""Safe read-only local tool capability probe for BLINDCHECK.

Discovers installed compilers, linters, type checkers, security scanners,
fuzzers, and test tools using an explicit allowlist of harmless version flags.
Never installs tools, never runs arbitrary repository scripts, and never
contacts external services.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

# Ensure sibling redact module is importable when invoked directly.
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from redact import redact_text

# (tool_name, binary, version_args, category, ecosystems)
TOOL_CATALOG: list[tuple[str, str, list[str], str, list[str]]] = [
    ("python3", "python3", ["--version"], "runtime", ["Python"]),
    ("pytest", "pytest", ["--version"], "test_runner", ["Python"]),
    ("ruff", "ruff", ["--version"], "linter", ["Python"]),
    ("mypy", "mypy", ["--version"], "type_checker", ["Python"]),
    ("bandit", "bandit", ["--version"], "security_sast", ["Python"]),
    ("pip-audit", "pip-audit", ["--version"], "sca", ["Python"]),
    ("node", "node", ["--version"], "runtime", ["JavaScript", "TypeScript"]),
    ("npm", "npm", ["--version"], "package_manager", ["JavaScript", "TypeScript"]),
    ("tsc", "tsc", ["--version"], "type_checker", ["TypeScript"]),
    ("eslint", "eslint", ["--version"], "linter", ["JavaScript", "TypeScript"]),
    ("go", "go", ["version"], "compiler_and_test", ["Go"]),
    ("govulncheck", "govulncheck", ["-version"], "sca", ["Go"]),
    ("golangci-lint", "golangci-lint", ["--version"], "linter", ["Go"]),
    ("rustc", "rustc", ["--version"], "compiler", ["Rust"]),
    ("cargo", "cargo", ["--version"], "build_and_test", ["Rust"]),
    ("cargo-audit", "cargo-audit", ["--version"], "sca", ["Rust"]),
    ("cargo-mutants", "cargo-mutants", ["--version"], "mutation_testing", ["Rust"]),
    ("gcc", "gcc", ["--version"], "compiler", ["C", "C++"]),
    ("g++", "g++", ["--version"], "compiler", ["C++"]),
    ("clang", "clang", ["--version"], "compiler", ["C", "C++"]),
    ("clang-tidy", "clang-tidy", ["--version"], "static_analysis", ["C", "C++"]),
    ("cppcheck", "cppcheck", ["--version"], "static_analysis", ["C", "C++"]),
    ("valgrind", "valgrind", ["--version"], "dynamic_analysis", ["C", "C++", "Rust"]),
    ("java", "java", ["-version"], "runtime", ["Java", "Kotlin"]),
    ("dotnet", "dotnet", ["--version"], "build_and_test", ["C#"]),
    ("php", "php", ["--version"], "runtime", ["PHP"]),
    ("ruby", "ruby", ["--version"], "runtime", ["Ruby"]),
    ("shellcheck", "shellcheck", ["--version"], "linter", ["Shell"]),
    ("semgrep", "semgrep", ["--version"], "security_sast", ["Multi"]),
    ("codeql", "codeql", ["--version"], "security_sast", ["Multi"]),
    ("trivy", "trivy", ["--version"], "sca_and_iac", ["Multi"]),
    ("osv-scanner", "osv-scanner", ["--version"], "sca", ["Multi"]),
    ("gitleaks", "gitleaks", ["version"], "secret_scan", ["Multi"]),
    ("git", "git", ["--version"], "vcs", ["Multi"]),
]


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def probe_tools(ecosystem_filter: set[str] | None = None, timeout: float = 5.0) -> dict[str, Any]:
    available: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []

    for name, binary, version_args, category, ecosystems in TOOL_CATALOG:
        if ecosystem_filter and not (set(ecosystems) & ecosystem_filter or "Multi" in ecosystems):
            continue
        path = shutil.which(binary)
        if not path:
            missing.append({
                "name": name,
                "category": category,
                "ecosystems": ecosystems,
                "available": False,
            })
            continue

        version: str | None = None
        note: str | None = None
        try:
            proc = subprocess.run(
                [path, *version_args],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            raw = (proc.stdout or proc.stderr).strip()
            first_line = raw.splitlines()[0] if raw else ""
            if first_line:
                version, _ = redact_text(first_line[:200])
            if proc.returncode != 0 and not version:
                note = f"Version probe exited with status {proc.returncode}"
        except subprocess.TimeoutExpired:
            note = f"Version probe timed out after {timeout}s"
        except OSError as exc:
            note = f"Version probe failed: {exc}"

        entry: dict[str, Any] = {
            "name": name,
            "path": path,
            "version": version,
            "category": category,
            "ecosystems": ecosystems,
            "available": True,
        }
        if note:
            entry["note"] = note
        available.append(entry)

    return {
        "probed_at": _utc_now(),
        "read_only": True,
        "installed_count": len(available),
        "missing_count": len(missing),
        "available": available,
        "missing": missing,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Safely probe locally installed verification tools (read-only, no installs)."
    )
    parser.add_argument(
        "--ecosystem",
        action="append",
        help="Filter to specific ecosystem (repeatable, e.g. --ecosystem Python --ecosystem Rust).",
    )
    parser.add_argument("--timeout", type=float, default=5.0, help="Per-tool version probe timeout in seconds.")
    parser.add_argument("--output", "-o", help="Write JSON output to file (stdout if omitted).")
    args = parser.parse_args(argv)

    if args.timeout <= 0 or args.timeout > 30:
        print("Error: --timeout must be between 0 and 30 seconds.", file=sys.stderr)
        return 2

    filt = set(args.ecosystem) if args.ecosystem else None
    result = probe_tools(ecosystem_filter=filt, timeout=args.timeout)
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
