# Verification Methodology Overview

This guide summarizes how BLINDCHECK combines five engineering assurance layers with independent verification stages. For operational checklists, read the corresponding files in `references/`.

## Why Five Layers?

| Layer | Question Answered | Why Other Layers Miss It |
|---|---|---|
| **1. Mathematical & Logical** | Is the underlying math, algorithm, and state logic right? | Functional tests often mirror the wrong formula; static analyzers rarely check domain invariants. |
| **2. Functional & Behavioral** | Does the software fulfill its intended contracts and edge cases? | Compiling cleanly does not prove business logic, error handling, or backward compatibility. |
| **3. Security & Trust** | Can an attacker violate confidentiality, integrity, or trust boundaries? | Functional happy paths never try malicious inputs, tenant swaps, or indirect prompt injection. |
| **4. Reliability & Concurrency** | Does it stay correct under races, timeouts, crashes, and load? | Single-threaded unit tests miss deadlocks, partial writes, leaks, and non-idempotent retries. |
| **5. Architectural & Integration** | Do individually sound components compose safely end-to-end? | File-level reviews miss unit mismatches, middleware gaps, schema drift, and lifecycle bugs. |

## Six-Stage Independence Pipeline

1. **Stage A — Contract Analysis:** Separate authoritative requirements from inferred provisional expectations; surface ambiguities.
2. **Stage B — Frozen Plan:** Write independent test scenarios, properties, and attack/failure cases *before* inspecting implementation patches.
3. **Stage C — Implementation Inspection:** Compare code against the frozen contract using language and architecture adapters.
4. **Stage D — Independent Execution:** Reuse existing local tools discovered by `scripts/probe-tools.py`; never fabricate missing runs.
5. **Stage E — Finding Reproduction:** Confirm reachability, trigger conditions, and evidence before assigning `CONFIRMED`.
6. **Stage F — Cross-Layer Correlation:** Connect multi-layer interactions and deduplicate findings.

## Evidence Over Claims

- Coverage percentages measure executed lines, not correctness.
- Tool exit `0` means the tool found no rule violations in what it scanned, not that the code is bug-free.
- `VERIFIED` means all applicable checks within the declared scope passed with sufficient evidence and zero unresolved material (`CRITICAL`/`HIGH`/`MEDIUM` `CONFIRMED`/`PROBABLE`) findings — never an unconditional mathematical proof.
