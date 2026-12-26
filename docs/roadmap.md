# BLINDCHECK Roadmap

## Completed in v1.1.0

- SARIF 2.1.0 exporter (`scripts/export-sarif.py`) with strict pre-export validation & redaction.
- Safe `--changed-since <ref>` / `--include-untracked` git diff scoping in `scripts/discover.py`.
- Incremental SHA-256 evidence provenance helper (`scripts/provenance.py` + `schemas/evidence-provenance.schema.json`).
- Expanded Draft 2020-12 schema validator (`oneOf`, `anyOf`, `allOf`, `not`, `if`/`then`/`else`, `patternProperties`, schema-valued `additionalProperties`, `maxItems`, `multipleOf`, `exclusiveMinimum`/`exclusiveMaximum`, `format: uri`/`email`).
- Expanded secret redaction (GitLab, Stripe, SendGrid, npm, PyPI + Shannon-entropy assignment check) and obfuscated prompt-injection detection (hidden HTML comments, zero-width Unicode).
- Full 5-layer checklists and fixture projects for Java (verified with `javac`, promoted to `explicitly_supported`), Kotlin, Swift, C#, PHP, and Ruby.
- QEMU/KVM/KUnit isolation checklists added to Embedded and Operating Systems adapters.
- Reproducible read-only CI workflow (`.github/workflows/blindcheck-ci.yml`).
- Opt-in LLM evaluation benchmark harness (`benchmarks/` + `scripts/score-benchmark.py`).

## Future Work (Requires External Environments / Ongoing Maintenance)

- Run live interactive validation across `claude` CLI and additional open Agent Skills-compatible hosts as their hook/subagent APIs evolve.
- Validate Kotlin, Swift, C#, PHP, and Ruby fixtures under their native toolchains (`kotlinc`, `swiftc`, `dotnet`, `php`, `ruby`) in CI matrix jobs and promote them to `explicitly_supported` once executed cleanly.
- Publish community-contributed opt-in benchmark reports across multiple models/hosts to track false-confirmed rates over time.
- Add optional CycloneDX/SPDX SBOM ingestion helpers for richer supply-chain correlation.
