# Installation & Compatibility

BLINDCHECK follows the open [Agent Skills specification](https://agentskills.io/specification) with `SKILL.md` at the package root (`name: blindcheck`).

## 1. Install via [skills.sh](https://skills.sh/) (`npx skills`)

Once pushed to a public GitHub repository, BLINDCHECK can be installed with the `skills` CLI (and is automatically indexed on `skills.sh` from install telemetry—no separate registry manifest is required):

```bash
# List available skills in the repository
npx skills add eshanized/blindcheck --list

# Install interactively (universal .agents/skills/blindcheck with optional agent symlinks)
npx skills add eshanized/blindcheck

# Install directly for Claude Code (copy mode)
npx skills add eshanized/blindcheck --skill blindcheck -a claude-code --copy

# Install locally from a cloned checkout
npx skills add /path/to/blindcheck --skill blindcheck -a claude-code --copy
```

*(Note: `npx skills add` installs the skill directory only. If you want the optional Claude Code specialist subagents or `PreToolUse` read-only hook, copy them manually as shown in Section 4 below.)*

## 2. Manual Installation (Any Agent Skills-Compatible Host)

Copy the `blindcheck/` directory into your host agent's documented skills directory (keeping `SKILL.md`, `references/`, `adapters/`, `schemas/`, `templates/`, and `scripts/` together). Verify the folder is named `blindcheck` so it matches `name: blindcheck` in `SKILL.md`.

```bash
# Universal project-level path
mkdir -p .agents/skills
cp -r /path/to/blindcheck .agents/skills/blindcheck
```

## 3. Claude Code CLI (Manual)

Project-level or user-level install (verify your Claude Code version's supported directories):

```bash
# Project-level
mkdir -p .claude/skills
cp -r /path/to/blindcheck .claude/skills/blindcheck

# User-level
mkdir -p ~/.claude/skills
cp -r /path/to/blindcheck ~/.claude/skills/blindcheck
```

## 4. Optional Claude Code Subagents & Read-Only Hook

BLINDCHECK works without subagents or hooks on any Agent Skills-compatible host. If you use Claude Code and want isolated Layer 1–5 specialist subagents or a deterministic read-only `PreToolUse` guard hook, copy them manually from `integrations/claude-code/`:

```bash
# Optional: isolated read-only subagents
mkdir -p .claude/agents
cp .claude/skills/blindcheck/integrations/claude-code/agents/*.md .claude/agents/

# Optional: inspect hooks/settings.example.json before merging into .claude/settings.json
mkdir -p .claude/hooks
cp .claude/skills/blindcheck/integrations/claude-code/hooks/readonly-guard.py .claude/hooks/
```

**BLINDCHECK never modifies `~/.claude/` or installs hooks automatically.**

## 5. Universal vs. Host-Specific Features

| Feature | Open Agent Skills Core | Claude Code Optional |
|---|---|---|
| Root `SKILL.md` metadata & workflow | Yes | Yes |
| `npx skills add` / `skills.sh` discovery & install | Yes | Yes |
| Progressive disclosure (`references/`, `adapters/`) | Yes | Yes |
| Helper scripts (`scripts/*.py`, stdlib-only Python 3.9+) | Yes | Yes |
| Isolated specialist subagents (`integrations/claude-code/agents/`) | Host-dependent | Yes |
| Deterministic `PreToolUse` read-only hook (`readonly-guard.py`) | Host-dependent | Yes |

## 6. Verify Package Integrity After Installing

```bash
python3 .agents/skills/blindcheck/scripts/validate-skill.py .agents/skills/blindcheck
```

*(Replace `.agents/skills/blindcheck` with `.claude/skills/blindcheck` or your host's skill path if different.)*
