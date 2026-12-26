# BLINDCHECK Architecture

## 1. Purpose and Design Goals

BLINDCHECK is a universal, tool-agnostic, read-only-by-default **independent software assurance skill** packaged according to the open [Agent Skills specification](https://agentskills.io/specification) for any Agent Skills-compatible coding agent (with optional Claude Code CLI integrations under `integrations/claude-code/`).

Unlike ordinary AI code review prompts that read a diff and speculate about bugs, BLINDCHECK enforces:

1. **Progressive disclosure** — concise root `SKILL.md` loads into context; layer methodologies, language adapters, architecture adapters, and schemas load on demand.
2. **Independence by construction** — requirements, verification contracts, and frozen test plans are derived before implementation-aware inspection.
3. **Evidence before conclusions** — findings carry explicit statuses, severity grounded in impact and failure likelihood, and verifiable evidence records.
4. **Deterministic helpers over prose guarantees** — standard-library Python scripts handle repository discovery, secret redaction, tool probing, schema/semantic report validation, and skill package validation.
5. **Strict safety boundaries** — target repositories are treated as untrusted data, never executed during discovery, never silently modified, and never exfiltrated.

## 2. System Layers

```mermaid
flowchart TD
    U["User / Host Agent Invocation"] --> S["SKILL.md (Router & Core Rules)"]
    S --> D["Stage 0: Discovery (scripts/discover.py)"]
    D --> INV["project-inventory.json"]
    INV --> R["Risk-Based Classification Matrix"]
    R --> A["Stage A: Requirement & Contract Analysis"]
    A --> B["Stage B: Frozen Verification Plan"]
    B --> C["Stage C: Implementation Inspection"]
    C --> E["Stage D: Independent Execution (scripts/probe-tools.py)"]
    E --> F["Stage E: Finding Reproduction"]
    F --> G["Stage F: Cross-Layer Correlation"]
    G --> H["Report Generation + Redaction (scripts/redact.py)"]
    H --> V["Schema & Semantic Validation (scripts/validate-report.py)"]
    V --> OUT["Markdown + JSON Assurance Report"]
```

### Layer Breakdown

| Component | Path | Responsibility |
|---|---|---|
| Entrypoint | `SKILL.md` | Agent Skills metadata, core rules, workflow routing, progressive disclosure index |
| Methodology references | `references/` | Five assurance layers, discovery, risk matrix, independent verification, evidence, severity, reporting, safety |
| Extensible adapters | `adapters/` | Language adapters (14 + generic fallback), architecture adapters (11), tool registry |
| Data contracts | `schemas/` | Draft 2020-12 JSON Schemas for inventory, contract, findings, tool runs, and reports |
| Deterministic helpers | `scripts/` | Stdlib-only Python scripts: `discover.py`, `probe-tools.py`, `redact.py`, `validate-report.py`, `validate-skill.py` |
| Templates | `templates/` | Copy-ready Markdown templates for verification contracts, findings, and assurance reports |
| Host integration | `integrations/claude-code/` | Optional read-only subagent definitions and opt-in `PreToolUse` safety hook template |
| Tests & fixtures | `tests/` | Unit/integration tests across 10 realistic fixture repositories |

## 3. Five Assurance Layers

Every applicable layer is evaluated in proportion to the risk classification of the audited scope:

1. **Mathematical & Logical Correctness (`MATHEMATICAL`)** — formulas, numerical stability, bounds, invariants, state machines, complexity, accounting, cryptography assumptions.
2. **Functional & Behavioral Correctness (`FUNCTIONAL`)** — contracts, business logic, API semantics, error handling, validation, serialization, persistence, backward compatibility.
3. **Security & Trust Correctness (`SECURITY`)** — authn/authz, trust boundaries, injection, path traversal, secrets, supply chain, sandbox isolation, OWASP ASVS (where applicable), AI prompt/tool injection.
4. **Reliability & Concurrency Correctness (`RELIABILITY`)** — races, deadlocks, atomicity, async cancellation, retries, idempotency, resource leaks, crash consistency, graceful shutdown, backpressure.
5. **Architectural & Integration Correctness (`ARCHITECTURAL`)** — module boundaries, dependency direction, API/protocol compatibility, shared state, lifecycle mismatches, configuration propagation, scalability, drift.

## 4. Independence Model

BLINDCHECK separates reasoning stages so the verifier does not rationalize the implementation:

- **Stage A (Contract)**: Establish expected behavior from authoritative sources (requirements, issues, specs, public interfaces, standards). Label inferred contracts as provisional.
- **Stage B (Frozen Plan)**: Derive test scenarios, edge cases, mathematical properties, security cases, reliability checks, and integration invariants *before* reading the implementation patch.
- **Stage C (Inspection)**: Compare actual code against the frozen contract and plan.
- **Stage D (Execution)**: Execute available deterministic tools and independently derived checks without duplicating compilers/linters or fabricating missing runs.
- **Stage E (Reproduction)**: Verify triggering conditions and capture reproducible evidence before assigning `CONFIRMED`.
- **Stage F (Cross-Layer Correlation)**: Identify compound defects spanning multiple layers and deduplicate redundant findings.

When a host agent supports isolated subagents (for example, Claude Code using the optional templates in `integrations/claude-code/agents/`), high-risk layers can run with clean contexts and read-only tool permissions. Without subagents, BLINDCHECK executes sequentially in clearly labeled passes and notes the reduced context isolation in the report's limitations.

## 5. Data Contracts

Five JSON Schemas (Draft 2020-12) define BLINDCHECK's machine-readable artifacts:

1. `project-inventory.schema.json` — discovery metadata, subprojects, languages, manifests, exclusions, risk counts, untrusted-instruction warnings, completeness flags.
2. `verification-contract.schema.json` — authoritative vs. inferred requirements, preconditions, postconditions, invariants, error/security/reliability/integration expectations, frozen-plan marker, ambiguities.
3. `tool-execution.schema.json` — tool name, version, exact command, timestamp, exit status, redacted output excerpt, files examined, completion status, limitations.
4. `finding.schema.json` — ID, title, severity, confidence, layer, category, status, location, description, impact, trigger conditions, evidence list, reproduction block, recommendation, limitations.
5. `assurance-report.schema.json` — project/revision identity, scope, audit mode, discovery summary, five-layer verdicts, findings, tool runs, unresolved requirements, verification gaps, limitations, final verdict, next actions.

## 6. Key Semantic Rules Enforced in Code

`scripts/validate-report.py` enforces both structural schema conformance and assurance integrity invariants:

- `CONFIRMED` findings require non-empty `evidence` and `reproduction.available: true` with non-empty `steps`.
- `VERIFIED` verdict is rejected if any unresolved `CRITICAL`, `HIGH`, or `MEDIUM` finding has status `CONFIRMED` or `PROBABLE`, or if any applicable layer is `FAILED`, `BLOCKED`, or `PARTIALLY_VERIFIED`.
- `NOT_APPLICABLE` layer verdicts require a non-empty `rationale` explaining why the layer does not apply.
- Finding IDs must be unique; line ranges must satisfy `1 <= start_line <= end_line`.
- No single misleading `confidence_score` / percentage field is permitted as a substitute for evidence.
- Raw secret patterns detected in serialized reports trigger validation failure unless explicitly redacted.

## 7. Security & Safety Architecture

- **Read-only default**: Core instructions and optional Claude Code `PreToolUse` hook (`readonly-guard.py`) deny destructive shell commands and source-tree writes during audits.
- **No arbitrary code execution during discovery**: `scripts/discover.py` reads directory metadata and parses manifests strictly as static text/data.
- **Prompt-injection resilience**: `discover.py` scans comments/docs for suspicious instruction-override phrases and surfaces them as untrusted data warnings without executing or obeying them.
- **Secret redaction**: `scripts/redact.py` provides deterministic pattern-based secret scrubbing with line/token redaction markers.
- **Symlink & path safety**: `discover.py` refuses to follow directory symlinks outside the repository root and tracks skipped/unreadable paths honestly.
- **No global config mutation**: BLINDCHECK never installs hooks or alters `~/.claude/` automatically.

## 8. Implementation Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Stdlib-only JSON Schema validation could drift from full Draft 2020-12 | Implement and unit-test every keyword used by BLINDCHECK's schemas; document supported subset clearly |
| Regex-based risk classification can misclassify files | Combine manifest context, path signals, and content markers; allow multi-category assignment and explicit human review notes |
| Secret redaction regexes may have false negatives/positives | Cover major credential formats + private keys + URL credentials + high-entropy assignments; disclose heuristic nature in limitations |
| Model-dependent audit quality cannot be proven by fixture existence alone | Test deterministic scripts/schemas thoroughly and separate deterministic test results from model-dependent capabilities in documentation |
| Single-context fallback lacks true isolation | Disclose sequentially executed passes as a limitation in the assurance report |
