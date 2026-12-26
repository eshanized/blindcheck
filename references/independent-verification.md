# Independent Verification Architecture (Stages A–F)

## 1. Why Independence Matters

When the same reasoning pass reads an implementation patch and writes its own check criteria, it tends to **rationalize the code it sees** — repeating wrong assumptions, missing omitted branches, and validating happy paths only.

BLINDCHECK counters this by separating contract derivation, test planning, implementation inspection, execution, reproduction, and cross-layer correlation.

## 2. Stage A: Requirement & Contract Analysis

Gather available sources and label each as `authoritative` or `provisional`:

- **Authoritative**: explicit user prompt, approved issue/ticket, accepted design doc, formal API spec (OpenAPI/Protobuf/JSON Schema), explicit regulatory/protocol standard, stated invariants.
- **Provisional** (when no authoritative spec exists): README claims, docstrings, public signatures, existing observable behavior, established domain conventions.

Derive:

1. Expected behavior (inputs → outputs → state changes).
2. Preconditions and postconditions.
3. Invariants that must always hold.
4. Error conditions and failure semantics.
5. Security/trust boundaries and caller privileges.
6. Concurrency, timeout, cancellation, and recovery expectations.
7. Compatibility and performance constraints.
8. **Ambiguities** — record missing or conflicting requirements explicitly instead of inventing behavior.

Output: Verification contract matching `schemas/verification-contract.schema.json` (human-readable version in `templates/verification-contract.md`).

## 3. Stage B: Independent Verification Planning (Freeze Point)

**Rule for Pull Request / Change Audits:** Derive and **freeze** the verification plan *before* reading the implementation patch.

For Repository Audits without an unapplied patch, derive expected behavior and test scenarios from public interfaces, specs, and domain invariants *before* deep-reading function bodies.

Define:

- Independently derived functional and boundary test cases.
- Mathematical formulas/identities/oracles (not copied from implementation comments).
- Negative and invalid-input cases.
- Security threat scenarios and trust-boundary abuse cases.
- Concurrency/failure/recovery scenarios.
- Integration and compatibility expectations.
- The exact **evidence type** required to satisfy each property.

Record `frozen_before_inspection: true` **only** if you genuinely froze the plan before inspecting the implementation. Never fake this flag.

## 4. Stage C: Implementation-Aware Inspection

Now inspect the implementation and compare line-by-line against the frozen contract and plan:

- Divergent assumptions between spec/interface and implementation.
- Missing branches, default cases, or unhandled error variants.
- Wrong state transitions, off-by-one errors, signedness/overflow/precision bugs.
- Trust-boundary bypasses, missing authorization checks, unsafe deserialization or shell construction.
- Race conditions, missing cancellation cleanup, non-idempotent retries, partial writes.
- Contract mismatches across callers, callees, schemas, migrations, and configs.
- Over-reliance on builder tests that only echo implementation bugs.

## 5. Stage D: Independent Execution

Run deterministic, reproducible checks using available host/project tools:

1. Probe tools first via `scripts/probe-tools.py`.
2. Run existing test suites to detect baseline regressions (note: passing builder tests never prove complete correctness).
3. Run independently derived checks in isolated temporary directories where practical.
4. Apply timeouts and resource limits; never run unbounded fuzzing or stress tests.
5. Record every invocation in `tool_executions[]` conforming to `schemas/tool-execution.schema.json` (command, version, timestamp, exit status, redacted output, files examined, completed flag, limitations).
6. If a needed tool is missing, record a **verification gap** — never fabricate output or assume the check would pass.

## 6. Stage E: Finding Reproduction

Before marking any finding `CONFIRMED`:

1. Confirm the affected code path exists and is reachable.
2. Identify the exact triggering conditions.
3. Reproduce the defect safely (local unit test, reproducer script in temp dir, sanitizer run, static proof of unreachable guard, differential comparison, etc.).
4. Capture redacted evidence tying command/input to observed failure.
5. Actively try to disprove the finding (check callers, middleware, compiler flags, preconditions, framework protections).
6. Assess realistic impact and note environmental limitations.

If reproduction is infeasible (missing runtime, hardware, credentials, production-only state), **downgrade** to `PROBABLE`, `POTENTIAL`, or `UNRESOLVED` and explain why.

## 7. Stage F: Cross-Layer Correlation

After individual layer passes finish, synthesize findings across layers:

- **Math → Security**: integer overflow/rounding error bypassing quota, rate limit, or access check.
- **Functional → Integration**: locally correct function called with wrong units, timezone, or encoding.
- **Reliability → Security**: fail-open timeout, race condition (TOCTOU) in permission check, cancellation leaving privileged subprocess running.
- **Architecture → Security**: safe internal DB query function exposed via an unauthenticated or unsanitized route.
- **Architecture → Reliability**: retry loop wrapping non-idempotent operation or missing backpressure across services.
- **Functional → Architecture**: subtle API response change breaking downstream compatibility.

Merge duplicate findings and record affected secondary layers in `cross_layers[]`.
