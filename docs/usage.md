# Usage Guide

## 1. Invoking BLINDCHECK

Depending on your host agent, BLINDCHECK activates automatically when you ask for an independent software audit, or explicitly via `/blindcheck`:

```text
/blindcheck
/blindcheck audit src/
/blindcheck file src/algorithm.py
/blindcheck changes
/blindcheck security
/blindcheck mathematical
/blindcheck deep
```

> These are natural-language/skill invocation examples routed by the host agent to `SKILL.md`. BLINDCHECK does not install a custom slash-command daemon or router.

## 2. Running the Deterministic Helpers Directly

You can run every helper script independently of an LLM:

```bash
# 1. Discover and classify a repository (read-only, never executes repo scripts)
python3 scripts/discover.py /path/to/repo --output /tmp/blindcheck-inventory.json

# 1b. Scope discovery strictly to files changed since a git ref
python3 scripts/discover.py /path/to/repo --changed-since HEAD~1 --include-untracked --output /tmp/diff-inv.json

# 2. Probe locally installed compilers, linters, scanners, and fuzzers
python3 scripts/probe-tools.py --ecosystem Python --ecosystem Rust

# 3. Redact secrets from captured logs before putting them in a report
python3 scripts/redact.py raw.log --output redacted.log
python3 scripts/redact.py --check report.json

# 4. Validate a JSON assurance report (schema + semantic rules + secret check)
python3 scripts/validate-report.py /tmp/blindcheck-report.json

# 5. Export a validated report to OASIS SARIF 2.1.0 (for GitHub/CI code scanning)
python3 scripts/export-sarif.py /tmp/blindcheck-report.json --output /tmp/blindcheck-report.sarif

# 6. Snapshot and verify SHA-256 provenance for safe incremental evidence reuse
python3 scripts/provenance.py snapshot /path/to/repo src/ --evidence-ref REPORT-001 --output /tmp/prov.json
python3 scripts/provenance.py verify /tmp/prov.json

# 7. Validate standalone artifacts
python3 scripts/validate-report.py --schema finding /tmp/finding.json
python3 scripts/validate-report.py --schema contract /tmp/contract.json
python3 scripts/validate-report.py --schema inventory /tmp/blindcheck-inventory.json
python3 scripts/validate-report.py --schema tool-execution /tmp/tool-run.json
python3 scripts/validate-report.py --schema provenance /tmp/prov.json

# 8. Score opt-in benchmark reports against ground truth
python3 scripts/score-benchmark.py benchmarks/ground-truth.json /tmp/blindcheck-eval --output /tmp/score.json

# 9. Validate the BLINDCHECK skill package itself
python3 scripts/validate-skill.py
```

## 3. Recommended Pull Request Workflow

1. Provide the PR description, issue, or design spec **without pasting the implementation diff first**.
2. Ask BLINDCHECK to complete **Stage A (Contract)** and **Stage B (Freeze Verification Plan)** and emit `verification-contract.json` (`frozen_before_inspection: true`).
3. Then provide the diff (optionally scoped with `scripts/discover.py --changed-since <base>`) for **Stage C (Inspection)**, **Stage D (Execution)**, **Stage E (Reproduction)**, and **Stage F (Correlation)**.
4. Validate the final JSON report with `scripts/validate-report.py` and optionally export SARIF via `scripts/export-sarif.py`.

## 4. Choosing Concise vs. Detailed Reports

- Small file/change audit → concise report (verdict, top findings, checks run, gaps, limitations).
- Repository, PR, or deep audit → detailed report including discovery table, exclusions, five-layer narratives, tool execution provenance, and prioritized next actions.
