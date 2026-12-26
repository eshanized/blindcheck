# BLINDCHECK Methodology & Audit Modes

## 1. Purpose

BLINDCHECK orchestrates independent, risk-proportional software assurance across arbitrary repositories. It adapts the discipline of NIST SP 800-218 (SSDF v1.1), NIST IR 8397 minimum developer verification practices, and applicable OWASP ASVS 5.0 requirements into a portable workflow that does not assume any single language or tool.

## 2. Core Assurance Loop

1. **Scope confirmation** — Confirm target, audit mode, revision (if VCS exists), read-only posture, and any user-authorized exceptions.
2. **Discovery (`references/discovery.md`)** — Enumerate files safely without executing repo scripts; identify languages, subprojects, manifests, boundaries, exclusions, and untrusted-instruction warnings.
3. **Risk classification (`references/risk-classification.md`)** — Map files to responsibility categories and assign per-layer depth (`DEEP`, `STANDARD`, `LIGHT`, `SKIP`).
4. **Independent contract & plan (`references/independent-verification.md`)** — Stages A and B derive expected behavior and freeze the verification plan before inspecting implementation details or patches.
5. **Implementation inspection & execution** — Stages C and D inspect code against the frozen plan and execute available deterministic tools.
6. **Reproduction & cross-layer correlation** — Stages E and F verify trigger conditions, rule out false positives, connect cross-layer interactions, and deduplicate findings.
7. **Reporting & validation (`references/reporting.md`)** — Emit Markdown and JSON reports, scrub secrets, validate against schemas and semantic invariants, and state honest limitations.

## 3. Audit Modes

| Mode | Scope | Depth | Key Requirement |
|---|---|---|---|
| `file` | Single file + direct imports/callers | Focused | Inspect callers/callees enough to validate contract assumptions |
| `directory` | Module/directory + boundary interfaces | Focused–Standard | Trace inputs entering and outputs leaving the directory |
| `change` | Uncommitted or specified diff + affected paths | Focused–Standard | Inspect callers and regression surface, not only changed lines |
| `pull_request` | PR description/spec + diff + impacted paths | Standard–Deep | **Freeze verification plan before reading the implementation patch** |
| `repository` | Whole repository (or all first-party subprojects) | Risk-proportional | Account for every file; explain every exclusion |
| `layer` | Single layer (`MATHEMATICAL`..`ARCHITECTURAL`) | Deep on target layer | Still record cross-layer triggers if discovered |
| `deep` | High-risk scope | Maximum feasible | Add property, differential, metamorphic, mutation, fuzz, or fault-injection checks where tools exist |
| `incremental` | Delta since prior verified report | Risk-proportional | Reuse prior evidence **only** if exact file/config/dependency hashes or revision prove it is fresh |

## 4. Incremental Evidence Reuse Rules

Never silently reuse stale evidence. Prior evidence is reusable only when all hold:

1. Target file contents are unchanged (hash or VCS commit match).
2. Direct dependencies, imported schemas, and relevant configs are unchanged.
3. Relevant tool version and invocation flags are unchanged.
4. No previously unresolved ambiguity or failure invalidated the check.

If provenance cannot be proven, re-run the check or mark it unverified.

## 5. Subagent Orchestration vs. Sequential Fallback

Create isolated specialist passes only when risk and size warrant it:

- **Use specialist subagents** for multi-module, security-critical, cryptographic, mathematical, or distributed repositories where context separation materially reduces confirmation bias.
- **Keep scope tight** — give each subagent only its layer guide, the frozen verification contract, relevant adapter, and scoped file paths. Never dump the full repository into five identical agents.
- **Prevent anchoring** — subagents must not read each other's draft findings before completing their own pass. The orchestrator performs Stage F cross-layer correlation and deduplication.
- **Sequential fallback** — if subagents are unavailable, execute one layer pass at a time with explicit pass headers, and record `"Subagent context isolation unavailable; passes executed sequentially in one context"` in `limitations`.

## 6. Standards Alignment

| Standard | How BLINDCHECK Uses It |
|---|---|
| NIST SP 800-218 (SSDF v1.1) | Grounds PW (Produce Well-Secured Software), PS (Protect Software), and RV (Respond to Vulnerabilities) verification outcomes |
| NIST IR 8397 | Maps minimum developer verification techniques (threat modeling, SAST, secret heuristics, built-in compiler checks, black/white-box tests, regression tests, fuzzing, DAST, SCA) to Layer 2–4 checks |
| OWASP ASVS 5.0 | Applies relevant chapter controls (`V1`–`V17`, L1/L2/L3) specifically to web, API, auth, token, OAuth/OIDC, crypto, and WebRTC software — never blindly to unrelated software |
| Testing literature | Property-based, differential, metamorphic, mutation, model-based, and coverage-guided fuzzing techniques selected by risk and tool availability |
