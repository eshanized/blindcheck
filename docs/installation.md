# Installation & Compatibility

EVALID follows the open [Agent Skills specification](https://agentskills.io/specification) with `SKILL.md` at the package root (`name: evalid`).

## 1. Claude Code CLI (Project-Level — Recommended)

Install inside a single repository:

```bash
mkdir -p .claude/skills
cp -r /path/to/evalid .claude/skills/evalid
```

Verify the skill folder is named `evalid` so it matches `name: evalid` in `SKILL.md`.

## 2. Claude Code CLI (User-Level)

Install for your user across repositories:

```bash
mkdir -p ~/.claude/skills
cp -r /path/to/evalid ~/.claude/skills/evalid
```

*(Note: verify your Claude Code version's supported user skills directory; current Claude Code docs use `~/.claude/skills/`.)*

## 3. Optional Claude Code Subagents & Read-Only Hook

EVALID works without subagents or hooks. If you want isolated Layer 1–5 specialist subagents or a deterministic read-only `PreToolUse` guard hook, copy them manually from `integrations/claude-code/`:

```bash
# Optional: isolated read-only subagents
mkdir -p .claude/agents
cp .claude/skills/evalid/integrations/claude-code/agents/*.md .claude/agents/

# Optional: inspect hooks/settings.example.json before merging into .claude/settings.json
mkdir -p .claude/hooks
cp .claude/skills/evalid/integrations/claude-code/hooks/readonly-guard.py .claude/hooks/
```

**EVALID never modifies `~/.claude/` or installs hooks automatically.**

## 4. Other Agent Skills-Compatible Agents

Copy the `evalid/` directory into the host agent's documented skills directory (keeping `SKILL.md`, `references/`, `adapters/`, `schemas/`, `templates/`, and `scripts/` together).

### Universal vs. Host-Specific Features

| Feature | Open Agent Skills Core | Claude Code Optional |
|---|---|---|
| Root `SKILL.md` metadata & workflow | Yes | Yes |
| Progressive disclosure (`references/`, `adapters/`) | Yes | Yes |
| Helper scripts (`scripts/*.py`, stdlib-only Python 3.9+) | Yes | Yes |
| Isolated specialist subagents (`integrations/claude-code/agents/`) | Host-dependent | Yes |
| Deterministic `PreToolUse` read-only hook (`readonly-guard.py`) | Host-dependent | Yes |

## 5. Verify Package Integrity After Installing

```bash
python3 .claude/skills/evalid/scripts/validate-skill.py .claude/skills/evalid
```
