# Reporting Format & Quality Standards

## 1. Output Formats

Produce assurance reports in:

1. **Markdown** (`templates/assurance-report.md`) — readable by engineers and maintainers.
2. **JSON** (`schemas/assurance-report.schema.json`) — machine-readable, validated by `scripts/validate-report.py`.
3. **Standalone finding records** (`schemas/finding.schema.json`) when exporting issues individually.

## 2. Scaling Report Detail

- **Concise report** (small file/change audits, low-risk scopes): keep executive overview crisp, list key checks, findings (if any), limitations, and verdict in 1–2 screens.
- **Detailed report** (repository, PR, deep, or high-risk audits): include full discovery summary, exclusions table, risk distribution, separate layer summaries, full finding blocks, tool execution records, verification gaps, and prioritized remediation plan.

Never bury `CRITICAL` or `HIGH` findings under long preamble — put the verdict and top findings immediately after the Executive Overview.

## 3. Required Report Sections

1. **Project identification** — name, root path, VCS/revision/branch/dirty state (when available).
2. **Audit scope & mode** — mode, targets, depth, read-only status, whether Stage B plan was frozen, whether subagent isolation was used, contract ID.
3. **Executive overview** — final verdict, rationale, highest-severity findings upfront.
4. **Discovery summary** — completeness, confidence, languages, technologies, file inventory counts, excluded files + reasons, risk distribution.
5. **Layer summaries** — separate summary and verdict for each of the 5 layers (plus engineering overview).
6. **Findings** — structured entries ordered by severity (`CRITICAL` → `INFO`).
7. **Tool execution records** — exact command, version, timestamp, exit status, redacted output excerpt, files examined, completed flag, limitations.
8. **Unresolved requirements & verification gaps** — explicit list of ambiguities, missing tools, and unverified areas.
9. **Limitations** — environmental, scope, model/isolation, and heuristic constraints.
10. **Recommended next actions** — prioritized, concrete remediation and follow-up verification steps.

## 4. Reporting Anti-Patterns to Avoid

- Do **not** present code coverage percentage as correctness.
- Do **not** present "tool ran with exit 0" as proof of security or correctness.
- Do **not** emit a single composite confidence percentage (e.g., "92% assured").
- Do **not** include raw secrets, credentials, tokens, or private keys in reports or command excerpts.
- Do **not** overwrite an existing report file without explicit user authorization — write to a new timestamped path or ask first.

## 5. Validation Command

Before finalizing a JSON report:

```bash
python3 scripts/validate-report.py <path/to/report.json>
```

You can also validate standalone files:

```bash
python3 scripts/validate-report.py --schema finding <path/to/finding.json>
python3 scripts/validate-report.py --schema contract <path/to/contract.json>
python3 scripts/validate-report.py --schema inventory <path/to/inventory.json>
python3 scripts/validate-report.py --schema tool-execution <path/to/tool-run.json>
```
