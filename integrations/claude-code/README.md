# Optional Claude Code Integration

These files are **optional** and **never installed automatically**. BLINDCHECK's root `SKILL.md` works independently under the open Agent Skills specification.

## 1. Isolated Read-Only Specialist Subagents (`agents/`)

Copy only the subagents you want into your project's `.claude/agents/` (or user-level `~/.claude/agents/`):

- `blindcheck-math-verifier.md` — Layer 1: Mathematical & logical correctness
- `blindcheck-functional-verifier.md` — Layer 2: Functional & behavioral correctness
- `blindcheck-security-verifier.md` — Layer 3: Security & trust correctness
- `blindcheck-reliability-verifier.md` — Layer 4: Reliability & concurrency correctness
- `blindcheck-architecture-verifier.md` — Layer 5: Architectural & integration correctness

Each definition restricts write tools via `disallowedTools: Write, Edit, MultiEdit` and instructs the subagent to remain read-only, avoid reading sibling subagents' findings before finishing, and report evidence-backed observations only.

## 2. Optional Opt-In Read-Only Guard Hook (`hooks/`)

`hooks/readonly-guard.py` is a Claude Code `PreToolUse` hook script that:

- Blocks `Write`, `Edit`, `MultiEdit`, and `NotebookEdit` calls targeting files inside the repository (allows writes only when `BLINDCHECK_ALLOW_REPORT_DIR` is explicitly set and the target stays within that directory).
- Blocks destructive `Bash` patterns (`rm -rf`, `git push`, `git commit`, `git reset --hard`, package installs, `chmod`/`chown`, `curl`/`wget` piped to shell, etc.).
- Exits with code `2` and writes the rejection reason to `stderr` (Claude Code's blocking contract).
- Fails closed (exit `2`) if stdin JSON cannot be parsed.

To enable locally in a project, inspect `hooks/settings.example.json` and merge it manually into `<project>/.claude/settings.json` only for audit sessions. **Never install it globally without understanding it will block normal edits.**
