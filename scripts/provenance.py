#!/usr/bin/env python3
"""Incremental evidence provenance tracker for BLINDCHECK.

Standard-library only. Computes SHA-256 hashes for target files, relevant
config/manifest files, and local tool versions so BLINDCHECK never silently
reuses stale audit evidence after code, config, or toolchain changes.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

_PROBE_SPEC = importlib.util.spec_from_file_location("probe_tools", _SCRIPT_DIR / "probe-tools.py")
if _PROBE_SPEC is None or _PROBE_SPEC.loader is None:
    raise RuntimeError("Could not load sibling probe-tools.py")
_probe_tools = importlib.util.module_from_spec(_PROBE_SPEC)
_PROBE_SPEC.loader.exec_module(_probe_tools)

SCHEMA_VERSION = "1.0.0"

CONFIG_FILENAMES = {
    "pyproject.toml",
    "setup.cfg",
    "setup.py",
    "requirements.txt",
    "poetry.lock",
    "uv.lock",
    "Cargo.toml",
    "Cargo.lock",
    "go.mod",
    "go.sum",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "tsconfig.json",
    "CMakeLists.txt",
    "meson.build",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "Gemfile",
    "Gemfile.lock",
    "composer.json",
    "composer.lock",
    "Package.swift",
    "ruff.toml",
    ".ruff.toml",
    "mypy.ini",
    ".eslintrc.json",
    "eslint.config.js",
}


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_rel(root: Path, candidate: Path) -> str:
    resolved = candidate.resolve()
    rel = resolved.relative_to(root.resolve())
    return rel.as_posix()


def _git_head(root: Path) -> str | None:
    if not (root / ".git").exists():
        return None
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        return proc.stdout.strip() if proc.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _collect_configs(root: Path, max_configs: int = 200) -> dict[str, str]:
    found: dict[str, str] = {}
    for name in sorted(CONFIG_FILENAMES):
        p = root / name
        if p.is_file() and not p.is_symlink():
            found[name] = _sha256_file(p)
            if len(found) >= max_configs:
                break
    return found


def build_provenance(
    root: Path,
    target_paths: list[str],
    *,
    ecosystems: set[str] | None = None,
    evidence_refs: list[str] | None = None,
    include_tools: bool = True,
) -> dict[str, Any]:
    """Build a deterministic evidence provenance snapshot."""
    resolved_root = root.resolve()
    if not resolved_root.is_dir():
        raise FileNotFoundError(f"Root directory does not exist: {root}")

    file_hashes: dict[str, str] = {}
    notes: list[str] = []

    for raw in sorted(target_paths):
        p = Path(raw)
        full = p if p.is_absolute() else (resolved_root / p)
        try:
            _safe_rel(resolved_root, full)
        except ValueError as exc:
            raise ValueError(f"Target path escapes repository root: {raw}") from exc
        if not full.exists():
            notes.append(f"Target path missing at snapshot time: {raw}")
            continue
        if full.is_symlink():
            notes.append(f"Skipped symlink target: {raw}")
            continue
        rel = _safe_rel(resolved_root, full)
        if full.is_file():
            file_hashes[rel] = _sha256_file(full)
        elif full.is_dir():
            for child in sorted(full.rglob("*")):
                if child.is_file() and not child.is_symlink() and "__pycache__" not in child.parts:
                    c_rel = _safe_rel(resolved_root, child)
                    file_hashes[c_rel] = _sha256_file(child)

    config_hashes = _collect_configs(resolved_root)
    tool_versions: dict[str, str | None] = {}
    if include_tools:
        probe = _probe_tools.probe_tools(ecosystem_filter=ecosystems, timeout=5.0)
        for item in probe["available"]:
            tool_versions[item["name"]] = item.get("version")

    return {
        "schema_version": SCHEMA_VERSION,
        "created_at": _utc_now(),
        "root_path": str(resolved_root),
        "revision": _git_head(resolved_root),
        "file_hashes": dict(sorted(file_hashes.items())),
        "config_hashes": dict(sorted(config_hashes.items())),
        "tool_versions": dict(sorted(tool_versions.items())),
        "evidence_refs": list(evidence_refs or []),
        "notes": notes,
    }


def verify_provenance(
    manifest: dict[str, Any],
    root: Path | None = None,
    *,
    check_tools: bool = True,
) -> dict[str, Any]:
    """Verify whether a saved provenance manifest is still fresh or stale."""
    resolved_root = (root or Path(manifest["root_path"])).resolve()
    reasons: list[str] = []
    modified_files: list[str] = []
    missing_files: list[str] = []
    config_changes: list[str] = []
    tool_changes: list[str] = []

    for rel, expected_hash in sorted(manifest.get("file_hashes", {}).items()):
        full = (resolved_root / rel).resolve()
        try:
            full.relative_to(resolved_root)
        except ValueError:
            missing_files.append(rel)
            reasons.append(f"file_escape:{rel}")
            continue
        if not full.is_file():
            missing_files.append(rel)
            reasons.append(f"file_missing:{rel}")
        elif _sha256_file(full) != expected_hash:
            modified_files.append(rel)
            reasons.append(f"file_modified:{rel}")

    current_configs = _collect_configs(resolved_root)
    old_configs = manifest.get("config_hashes", {})
    for cfg in sorted(set(old_configs) | set(current_configs)):
        if old_configs.get(cfg) != current_configs.get(cfg):
            config_changes.append(cfg)
            reasons.append(f"config_changed:{cfg}")

    if check_tools:
        old_tools = manifest.get("tool_versions", {})
        if old_tools:
            probe = _probe_tools.probe_tools(timeout=5.0)
            current_tools = {item["name"]: item.get("version") for item in probe["available"]}
            for tname, old_ver in sorted(old_tools.items()):
                cur_ver = current_tools.get(tname)
                if cur_ver != old_ver:
                    tool_changes.append(f"{tname}: {old_ver!r} -> {cur_ver!r}")
                    reasons.append(f"tool_changed:{tname}")

    fresh = not reasons
    return {
        "fresh": fresh,
        "status": "FRESH" if fresh else "STALE",
        "root_path": str(resolved_root),
        "modified_files": modified_files,
        "missing_files": missing_files,
        "config_changes": config_changes,
        "tool_changes": tool_changes,
        "reasons": reasons,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Snapshot or verify SHA-256 provenance for incremental BLINDCHECK evidence reuse."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    snap = sub.add_parser("snapshot", help="Create a provenance snapshot JSON.")
    snap.add_argument("root", help="Repository root directory.")
    snap.add_argument("targets", nargs="+", help="Relative or in-root files/directories to hash.")
    snap.add_argument("--ecosystem", action="append", help="Optional ecosystem filter for tool versions.")
    snap.add_argument("--evidence-ref", action="append", help="Optional evidence/report ID reference.")
    snap.add_argument("--no-tools", action="store_true", help="Skip local tool version hashing.")
    snap.add_argument("--output", "-o", help="Write JSON output to file (stdout if omitted).")

    ver = sub.add_parser("verify", help="Verify freshness of a provenance snapshot; exits 1 if stale.")
    ver.add_argument("manifest", help="Path to saved provenance snapshot JSON.")
    ver.add_argument("--root", help="Override repository root path.")
    ver.add_argument("--no-tools", action="store_true", help="Skip tool version drift check.")

    args = parser.parse_args(argv)

    if args.command == "snapshot":
        try:
            data = build_provenance(
                Path(args.root),
                args.targets,
                ecosystems=set(args.ecosystem) if args.ecosystem else None,
                evidence_refs=args.evidence_ref,
                include_tools=not args.no_tools,
            )
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        payload = json.dumps(data, indent=2) + "\n"
        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(payload, encoding="utf-8")
        else:
            sys.stdout.write(payload)
        return 0

    mpath = Path(args.manifest)
    if not mpath.is_file():
        print(f"Error: manifest not found: {mpath}", file=sys.stderr)
        return 2
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON: {exc}", file=sys.stderr)
        return 1

    result = verify_provenance(
        manifest,
        root=Path(args.root) if args.root else None,
        check_tools=not args.no_tools,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["fresh"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
