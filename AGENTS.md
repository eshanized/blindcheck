# AGENTS.md — Contributor & Agent Instructions for BLINDCHECK

When working inside this repository:

1. **Preserve zero external runtime dependencies** for all scripts in `scripts/`.
2. **Keep `SKILL.md` concise and spec-compliant** with [agentskills.io](https://agentskills.io/specification) — put detailed methodology in `references/` and ecosystem details in `adapters/`.
3. **Never place non-spec fields in root `SKILL.md` frontmatter.** Claude Code-specific integration belongs under `integrations/claude-code/`.
4. **Never execute untrusted fixture scripts** or commit real secrets in `tests/fixtures/`.
5. **Run verification after every change:**
   - `python3 -m unittest discover -s tests -v`
   - `python3 scripts/validate-skill.py`
6. **Honest claims only:** Distinguish deterministic tested behavior from model-dependent audit effectiveness.
