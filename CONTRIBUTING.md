# Contributing to BLINDCHECK

Thank you for helping improve BLINDCHECK.

## Principles for Contributions

1. **Keep the core language-agnostic.** Ecosystem-specific advice belongs in `adapters/languages/` or `adapters/architectures/`.
2. **Honesty over breadth.** Never mark an adapter `explicitly_supported` unless it contains concrete failure modes, safe read-only commands, layer guidance, and honest limitations.
3. **Zero unnecessary dependencies.** Helper scripts in `scripts/` must remain Python standard-library only unless strongly justified and approved.
4. **Evidence over claims.** Every new script behavior or schema rule requires real tests in `tests/`.
5. **Strict Agent Skills compatibility.** Root `SKILL.md` frontmatter must stay valid under the open Agent Skills specification.

## Adding or Updating an Adapter

Follow [docs/adapter-development.md](docs/adapter-development.md).

## Running Checks Before Submitting

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate-skill.py
```

Ensure all documentation links resolve, no empty files exist, and no raw secrets appear anywhere in commits or fixtures.
