# Security Policy

## Scope

BLINDCHECK is designed to inspect arbitrary, potentially untrusted software repositories safely. Security-relevant components include:

- `scripts/discover.py` (path/symlink containment, no arbitrary script execution, resource bounds, prompt-injection detection)
- `scripts/probe-tools.py` (allowlisted read-only version probes, timeouts)
- `scripts/redact.py` (secret redaction and leak detection)
- `scripts/validate-report.py` (`$ref` path traversal containment, secret-leak validation, verdict integrity)
- `integrations/claude-code/hooks/readonly-guard.py` (opt-in read-only `PreToolUse` enforcement)

## Reporting a Vulnerability

Please report suspected vulnerabilities privately to the repository maintainers with:

- Affected file(s) and line numbers.
- Minimal synthetic reproduction steps (never include real third-party secrets or live target exploits).
- Expected vs. actual behavior and impact.

## Known Security Boundaries

- **Skill instructions are not a hard sandbox.** Host agent permissions, container/VM isolation, and optional deterministic hooks provide enforcement.
- **Pattern-based secret redaction is heuristic.** It reduces leakage risk for common formats but cannot guarantee detection of arbitrary custom secret formats.
- **Do not execute untrusted target repos outside isolated environments.**
