# Severity & Verdict Model

## 1. Severity Levels

Assign severity from **actual impact + likelihood / exploitability**, never from code complexity or aesthetics.

| Severity | Criteria | Examples |
|---|---|---|
| `CRITICAL` | Catastrophic impact with feasible trigger: remote code execution, auth bypass, cross-tenant data compromise, key compromise, silent severe data loss/corruption, severe safety hazard | Unauthenticated RCE, broken JWT verification, SQLi dumping DB, non-atomic wallet debit doubling money |
| `HIGH` | Serious functional failure, privilege/boundary violation, major reliability crash, or high-impact security flaw requiring realistic preconditions | IDOR/BOLA, path traversal reading arbitrary files, deadlock freezing core service, silent accounting overflow |
| `MEDIUM` | Meaningful defect with constrained scope, non-trivial preconditions, or moderate impact | Missing timeout causing worker exhaustion under outage, XSS requiring user interaction, partial validation gap |
| `LOW` | Minor defect, limited edge-case failure, or defense-in-depth gap with minimal direct impact | Inconsistent error code on rare input, minor resource leak in short-lived CLI, weak non-security test assertion |
| `INFO` | Informational observation, missing verification note, specification ambiguity, or architectural improvement without current defect | Missing fuzz harness for parser, undocumented invariant, style/complexity drift |

## 2. Confidence Levels

Report confidence **qualitatively** — never invent a fake numeric percentage like "87% sure":

- `HIGH` — directly reproduced or backed by strong deterministic evidence with minimal assumptions.
- `MEDIUM` — strong static trace or partial execution evidence; one or more runtime assumptions remain unverified.
- `LOW` — indirect signal, ambiguous specification, or limited visibility into callers/environment.

## 3. Assurance Verdicts

Every layer and the overall report must carry exactly one verdict:

| Verdict | Definition | Guardrails |
|---|---|---|
| `VERIFIED` | All applicable required checks completed with sufficient evidence; **no unresolved material findings** (`CRITICAL`/`HIGH`/`MEDIUM` with `CONFIRMED` or `PROBABLE`) remain within declared scope | Does **not** mean defect-free or mathematically proven. Rejected by `validate-report.py` if blockers exist. |
| `PARTIALLY_VERIFIED` | Some checks completed with evidence, but meaningful verification remains incomplete (missing tools, skipped deep checks, uninspected modules, unresolved `LOW` or `POTENTIAL` items) | State exact completed vs. incomplete checks |
| `FAILED` | One or more reproducible defects (`CONFIRMED`, or material `PROBABLE` explicitly escalated) violate an applicable requirement or invariant | Link directly to failing finding IDs |
| `BLOCKED` | Verification could not proceed adequately due to missing dependencies, credentials, permissions, hardware, infrastructure, or authoritative requirements | State exact blocker and what unblocks it |
| `NOT_APPLICABLE` | Layer genuinely does not apply to the audited scope (e.g., `MATHEMATICAL` on pure static README edit) | Requires explicit non-empty rationale. Never use to hide skipped work. |

## 4. Verdict Precedence (Overall Report)

1. If any applicable layer is `FAILED` (confirmed defect violating a requirement/invariant) → overall `FAILED`.
2. Else if required verification could not execute meaningfully across the scope → overall `BLOCKED`.
3. Else if any applicable layer is `PARTIALLY_VERIFIED` or `BLOCKED`, or discovery is incomplete, or material gaps remain → overall `PARTIALLY_VERIFIED`.
4. Else if all applicable layers are `VERIFIED` (and no unresolved `CRITICAL`/`HIGH`/`MEDIUM` `CONFIRMED`/`PROBABLE` findings) → overall `VERIFIED`.
5. If every layer is genuinely `NOT_APPLICABLE` (e.g., empty/non-code scope) → `NOT_APPLICABLE`.
