#!/usr/bin/env python3
"""Validate an BLINDCHECK Agent Skill package against agentskills.io rules.

Standard-library only. Verifies:
- SKILL.md YAML frontmatter syntax and required Agent Skills fields
- name pattern, length, and match against parent directory name
- description/compatibility/metadata constraints
- internal relative Markdown links resolve to real files
- JSON schemas parse cleanly
- Python helper scripts compile cleanly
- no zero-byte files inside the skill package
"""

from __future__ import annotations

import argparse
import json
import py_compile
import re
from pathlib import Path
from typing import Any

ALLOWED_FRONTMATTER_FIELDS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}

ALLOWED_CLAUDE_SUBAGENT_FIELDS = {
    "name",
    "description",
    "tools",
    "disallowedTools",
    "model",
    "permissionMode",
    "skills",
    "hooks",
    "mcpServers",
    "maxTurns",
    "memory",
    "effort",
    "background",
    "autoCompactWindow",
    "initialPrompt",
    "omitClaudeMd",
    "isolation",
}

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)]*)?\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
FENCE_RE = re.compile(r"```[\s\S]*?```")


def parse_simple_yaml_frontmatter(text: str) -> tuple[dict[str, Any], str, list[str]]:
    """Parse SKILL.md YAML frontmatter using stdlib only."""
    errors: list[str] = []
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text, ["Missing opening YAML frontmatter delimiter '---'"]

    lines = text.splitlines()
    end_idx: int | None = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, text, ["Missing closing YAML frontmatter delimiter '---'"]

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    data: dict[str, Any] = {}

    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0].isspace():
            errors.append(f"Unexpected indentation at frontmatter line {i + 2}: {raw!r}")
            i += 1
            continue
        if ":" not in raw:
            errors.append(f"Invalid frontmatter entry at line {i + 2}: {raw!r}")
            i += 1
            continue

        key, _, rest = raw.partition(":")
        key = key.strip()
        rest = rest.strip()

        if rest in {">", "|", ">-", "|-"}:
            folded: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith(" ") or fm_lines[i].startswith("\t") or not fm_lines[i].strip()):
                if fm_lines[i].strip():
                    folded.append(fm_lines[i].strip())
                i += 1
            data[key] = " ".join(folded) if rest.startswith(">") else "\n".join(folded)
            continue

        if rest == "":
            # Nested string-to-string mapping (e.g., metadata:)
            nested: dict[str, str] = {}
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith(" ") or fm_lines[i].startswith("\t") or not fm_lines[i].strip()):
                sub = fm_lines[i].strip()
                if not sub or sub.startswith("#"):
                    i += 1
                    continue
                if ":" not in sub:
                    errors.append(f"Invalid nested mapping entry under '{key}': {sub!r}")
                else:
                    sk, _, sv = sub.partition(":")
                    nested[sk.strip()] = sv.strip().strip('"').strip("'")
                i += 1
            data[key] = nested
            continue

        if (rest.startswith('"') and rest.endswith('"')) or (rest.startswith("'") and rest.endswith("'")):
            rest = rest[1:-1]
        data[key] = rest
        i += 1

    return data, body, errors


def validate_skill_package(skill_dir: Path, check_parent_match: bool = True) -> list[str]:
    errors: list[str] = []
    skill_dir = skill_dir.resolve()
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"Missing required root SKILL.md in {skill_dir}"]

    fm, body, parse_errors = parse_simple_yaml_frontmatter(skill_md.read_text(encoding="utf-8"))
    errors.extend(parse_errors)

    # Required fields
    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("SKILL.md frontmatter missing required non-empty 'name'")
    else:
        if len(name) > 64:
            errors.append(f"SKILL.md 'name' exceeds 64 characters ({len(name)})")
        if not NAME_RE.match(name):
            errors.append(f"SKILL.md 'name' ({name!r}) must be lowercase alphanumeric and single hyphens only")
        if check_parent_match and skill_dir.name != name:
            errors.append(f"SKILL.md 'name' ({name!r}) does not match parent directory name ({skill_dir.name!r})")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append("SKILL.md frontmatter missing required non-empty 'description'")
    elif len(desc) > 1024:
        errors.append(f"SKILL.md 'description' exceeds 1024 characters ({len(desc)})")

    compat = fm.get("compatibility")
    if compat is not None:
        if not isinstance(compat, str):
            errors.append("SKILL.md 'compatibility' must be a string")
        elif len(compat) > 500:
            errors.append(f"SKILL.md 'compatibility' exceeds 500 characters ({len(compat)})")

    meta = fm.get("metadata")
    if meta is not None:
        if not isinstance(meta, dict):
            errors.append("SKILL.md 'metadata' must be a string-to-string mapping")
        else:
            for k, v in meta.items():
                if not isinstance(k, str) or not isinstance(v, str):
                    errors.append(f"SKILL.md 'metadata.{k}' must map string to string")

    for k in fm:
        if k not in ALLOWED_FRONTMATTER_FIELDS:
            errors.append(f"SKILL.md contains non-spec frontmatter field '{k}'")

    if len(body.strip()) < 200:
        errors.append("SKILL.md body appears unexpectedly short (< 200 chars)")

    # Check empty files across package (skip tests/fixtures where empty files could be intentional)
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(skill_dir)
        if "__pycache__" in rel.parts or ".git" in rel.parts:
            continue
        if rel.parts[:2] == ("tests", "fixtures"):
            continue
        if p.stat().st_size == 0:
            errors.append(f"Empty file detected: {rel.as_posix()}")

    # Check relative markdown links in SKILL.md, README.md, docs/, references/, adapters/
    md_files: list[Path] = []
    for candidate in (skill_dir / "SKILL.md", skill_dir / "README.md", skill_dir / "CONTRIBUTING.md", skill_dir / "AGENTS.md"):
        if candidate.is_file():
            md_files.append(candidate)
    for sub in ("docs", "references", "adapters", "templates", "integrations"):
        sub_dir = skill_dir / sub
        if sub_dir.is_dir():
            md_files.extend(sorted(sub_dir.rglob("*.md")))

    for md in md_files:
        text = md.read_text(encoding="utf-8", errors="replace")
        # Strip fenced code blocks and inline code so example links don't false-positive
        cleaned = FENCE_RE.sub("", text)
        cleaned = INLINE_CODE_RE.sub("", cleaned)
        for match in MD_LINK_RE.finditer(cleaned):
            href = match.group(1)
            if href.startswith(("http://", "https://", "mailto:", "file://")):
                continue
            target = (md.parent / href).resolve()
            if not target.exists():
                errors.append(f"Broken relative link in {md.relative_to(skill_dir).as_posix()}: '{href}'")

    # Check JSON schemas parse cleanly
    schemas_dir = skill_dir / "schemas"
    if schemas_dir.is_dir():
        for sp in sorted(schemas_dir.glob("*.json")):
            try:
                json.loads(sp.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON schema {sp.relative_to(skill_dir).as_posix()}: {exc}")

    # Compile Python scripts
    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for pyf in sorted(scripts_dir.glob("*.py")):
            try:
                py_compile.compile(str(pyf), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(f"Python syntax error in {pyf.relative_to(skill_dir).as_posix()}: {exc}")

    # Validate Claude Code subagent markdown definitions if present
    agents_dir = skill_dir / "integrations" / "claude-code" / "agents"
    if agents_dir.is_dir():
        for af in sorted(agents_dir.glob("*.md")):
            afm, _, aerr = parse_simple_yaml_frontmatter(af.read_text(encoding="utf-8"))
            for e in aerr:
                errors.append(f"{af.relative_to(skill_dir).as_posix()}: {e}")
            for req in ("name", "description"):
                if not afm.get(req):
                    errors.append(f"{af.relative_to(skill_dir).as_posix()}: missing required '{req}'")
            for k in afm:
                if k not in ALLOWED_CLAUDE_SUBAGENT_FIELDS:
                    errors.append(f"{af.relative_to(skill_dir).as_posix()}: unsupported Claude Code subagent field '{k}'")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate BLINDCHECK Agent Skill package structure and metadata.")
    parser.add_argument("path", nargs="?", default=str(Path(__file__).resolve().parent.parent), help="Skill root directory.")
    parser.add_argument("--no-parent-match", action="store_true", help="Skip requiring parent directory name == SKILL.md name.")
    args = parser.parse_args(argv)

    errors = validate_skill_package(Path(args.path), check_parent_match=not args.no_parent_match)
    if errors:
        print(f"SKILL VALIDATION FAILED ({len(errors)} issue(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"SKILL VALIDATION PASSED: {Path(args.path).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
