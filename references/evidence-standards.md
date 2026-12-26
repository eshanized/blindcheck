# Evidence Standards & Finding Statuses

## 1. Evidence Hierarchy

Prefer stronger, reproducible evidence over prose review (strongest first):

1. **Formal proof / checked model** — tool-verified theorem, SMT/Z3 proof, checked state-space model.
2. **Executable reproducer / differential / property / fuzz crash** — deterministic failing test or counterexample directly demonstrating violation.
3. **Runtime / integration / sanitizer / race detector output** — real runtime observation (e.g., ASan/TSan/Go `-race` failure).
4. **Deterministic static analysis / dependency / secret scan** — reproducible tool output tied to exact file/line and rule (still verify to rule out false positives!).
5. **Configuration / schema / contract mismatch check** — verified structural inconsistency between two explicit artifacts.
6. **Code inspection** — reasoned static trace of reachable code paths (never alone sufficient for `CONFIRMED` if runtime behavior depends on unverified external state).
7. **Unverified assumption / hypothesis** — noted explicitly as gap or `POTENTIAL`/`UNRESOLVED`, never as a defect.

## 2. Finding Classifications

Always distinguish what kind of observation you are reporting:

| Classification | Meaning |
|---|---|
| `confirmed_defect` | Proven violation of requirement, invariant, or security boundary with reproducible evidence |
| `probable_defect` | Strong evidence from reachable code path/analysis, but full reproduction blocked or incomplete |
| `potential_risk` | Plausible failure or vulnerability conditioned on unverified runtime/deployment assumptions |
| `design_weakness` | Maintainability, fragility, or defense-in-depth flaw without an immediate functional/security break |
| `missing_verification` | Lack of tests, oracle, or checks needed to establish a critical property |
| `specification_ambiguity` | Missing, vague, or conflicting requirement preventing a clear pass/fail determination |
| `environmental_limitation` | Missing tool, dependency, platform, or permission preventing verification |
| `unverified_assumption` | Implicit assumption in code or audit scope that could not be verified |

## 3. Finding Statuses

| Status | Requirements |
|---|---|
| `CONFIRMED` | **Mandatory:** affected path verified reachable, non-empty `evidence[]`, AND `reproduction.available: true` with non-empty `steps[]` (enforced by `scripts/validate-report.py`) |
| `PROBABLE` | Strong concrete trace/static evidence exists, but direct reproduction could not be executed or relies on one minor unverified assumption |
| `POTENTIAL` | Plausible issue requiring additional context, config, or runtime conditions to materialize |
| `UNRESOLVED` | Evidence is conflicting or incomplete; requires human/maintainer input or additional environment |
| `FALSE_POSITIVE` | Investigated candidate explicitly disproven with evidence (kept only when useful for audit trail) |
| `FIXED_AND_REVERIFIED` | Previously confirmed finding re-tested after remediation with fresh evidence |

## 4. Prohibited Claims

Never state:

- "All tests passed" if tests were skipped, filtered, or not run.
- "Vulnerability confirmed" based solely on reading suspicious code without checking guards or reproducing.
- "Mathematically proven" when only inspected or tested on a few examples.
- "Full repository audited" when only a subset was inspected or discovery was incomplete.
- "Zero bugs" or "100% secure" — assurance establishes evidence within a bounded scope, never perfection.
