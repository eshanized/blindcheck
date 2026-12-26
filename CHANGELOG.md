# Changelog

All notable changes to BLINDCHECK will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-26

### Added

- `scripts/export-sarif.py`: OASIS SARIF 2.1.0 exporter gated by report schema, semantic rules, and secret-leak validation.
- `scripts/provenance.py` & `schemas/evidence-provenance.schema.json`: SHA-256 snapshot/verify provenance tracking for safe incremental evidence reuse.
- `scripts/discover.py`: safe `--changed-since <ref>` / `--include-untracked` git diff scoping with ref-injection protection, plus hidden HTML comment & zero-width Unicode prompt-injection detection.
- `scripts/score-benchmark.py` & `benchmarks/`: opt-in LLM evaluation harness (`ground-truth.json` + precision/recall/F1/false-confirmed-rate scorer).
- `.github/workflows/blindcheck-ci.yml`: pinned, read-only CI workflow running tests, skill validation, self-discovery validation, tool probe, and provenance checks.
- Fixture repositories for Java (verified with `javac` and promoted to `explicitly_supported`), Kotlin, Swift, C#, PHP, and Ruby.

### Changed

- Expanded `scripts/validate-report.py` Draft 2020-12 JSON Schema subset (`allOf`, `anyOf`, `oneOf`, `not`, `if`/`then`/`else`, `patternProperties`, schema-valued `additionalProperties`, `maxItems`, `multipleOf`, `exclusiveMinimum`/`exclusiveMaximum`, `format: uri`/`email`).
- Expanded `scripts/redact.py` with GitLab, Stripe, SendGrid, npm, PyPI patterns and Shannon-entropy detection for unprefixed high-entropy secret assignments.
- Deepened Kotlin, Swift, C#, PHP, Ruby, Java, Embedded, and Operating Systems adapters (including QEMU/KVM/KUnit isolation checklists).

## [1.0.0] - 2026-12-26

### Added

- Portable Agent Skills package (`SKILL.md`) following `agentskills.io` specification.
- Five-layer assurance methodology references (`MATHEMATICAL`, `FUNCTIONAL`, `SECURITY`, `RELIABILITY`, `ARCHITECTURAL`), plus discovery, risk classification, independent verification (Stages A–F), evidence standards, severity/verdict model, reporting, and safety boundaries.
- Five Draft 2020-12 JSON Schemas (`project-inventory`, `verification-contract`, `finding`, `tool-execution`, `assurance-report`).
- Five zero-dependency Python helper scripts: `discover.py`, `probe-tools.py`, `redact.py`, `validate-report.py`, and `validate-skill.py`.
- 15 language adapters (8 explicitly supported, 6 partially supported, 1 generic fallback), 11 architecture adapters, and tool capability registry.
- Optional Claude Code integration templates: 5 read-only specialist subagent definitions and an opt-in `PreToolUse` read-only guard hook.
- Markdown templates for verification contracts, findings, and assurance reports.
- Comprehensive `unittest` test suite covering 10 fixture repositories, schema validation, semantic assurance gates, secret redaction, hook safety, tool probing, and skill package integrity.
- Full documentation (`docs/`) including architecture, installation, usage, verification methodology, adapter development, limitations, roadmap, and sample assurance report.
