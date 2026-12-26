# Sample BLINDCHECK Assurance Report *(Illustrative Synthetic Example)*

> **Note:** This is a synthetic example illustrating BLINDCHECK's report structure and evidence standards — not a live audit of an external product.

- **Report ID:** `REPORT-2026-EXAMPLE-001`
- **Project:** `ledger-service` (`/example/ledger-service`, commit `a1b2c3d`, branch `main`, dirty: `false`)
- **Mode / Scope:** `pull_request` — `src/billing.py`, `src/api.py` (`standard`)
- **Read-only audit:** `true`
- **Independent plan frozen before inspection:** `true`
- **Isolated subagents used:** `false` *(sequential fallback disclosed below)*
- **Verification contract:** `CONTRACT-LEDGER-042`

## Verdict: `FAILED`

> Two reproducible defects were confirmed: a financial rounding-conservation bug (`BLINDCHECK-0001`, Layer 1) and a missing tenant ownership check on invoice download (`BLINDCHECK-0002`, Layer 3). One reliability gap (`BLINDCHECK-0003`, Layer 4) remains `PROBABLE` due to unavailable load-test environment.

## Executive Overview

| ID | Severity | Status | Layer | Title |
|---|---|---|---|---|
| `BLINDCHECK-0001` | `HIGH` | `CONFIRMED` | `MATHEMATICAL` | Line-item rounding drifts total by $0.01 on 3-way split |
| `BLINDCHECK-0002` | `CRITICAL` | `CONFIRMED` | `SECURITY` | Invoice download endpoint omits tenant ownership check (BOLA/IDOR) |
| `BLINDCHECK-0003` | `MEDIUM` | `PROBABLE` | `RELIABILITY` | Outbound webhook client lacks request timeout |

## Discovery Summary

- **Completeness:** complete (`HIGH` confidence)
- **Languages:** Python (`explicitly_supported`), SQL (`generic_fallback`)
- **Inventory:** 18 first-party files, 4 excluded (`__pycache__`, `.git`, generated proto), 0 unknown, 1 subproject
- **Risk distribution:** CRITICAL: 2 | HIGH: 4 | MEDIUM: 6 | LOW: 4 | INFO: 2

## Five-Layer Summary

| Layer | Verdict | Checks Performed | Gaps |
|---|---|---|---|
| Mathematical & Logical | `FAILED` | Independent Decimal conservation check on split billing | Mutation testing (`mutmut`) unavailable |
| Functional & Behavioral | `PARTIALLY_VERIFIED` | Unit & boundary tests on invoice creation | Full migration rollback not executed |
| Security & Trust | `FAILED` | Route authz matrix + cross-tenant reproducer | SCA (`pip-audit`) not run (offline) |
| Reliability & Concurrency | `PARTIALLY_VERIFIED` | Static check of outbound HTTP timeouts & retries | Live timeout fault injection not executed |
| Architectural & Integration | `VERIFIED` | Schema-to-API field trace & middleware ordering | None within declared PR scope |

## Findings

### `BLINDCHECK-0002` — Invoice download endpoint omits tenant ownership check (BOLA/IDOR)
- **Severity:** `CRITICAL` | **Confidence:** `HIGH` | **Status:** `CONFIRMED`
- **Layer:** `SECURITY` (Cross-layer: `ARCHITECTURAL`) | **Category:** `authorization`
- **Location:** `src/api.py:84-97` (`download_invoice`)
- **Attacker capability:** Authenticated user in Tenant A knowing or guessing an invoice ID belonging to Tenant B.
- **Affected boundary:** Tenant isolation boundary (OWASP ASVS `v5.0.0-8.2.1`).
- **Evidence (`test`):** Synthetic local test client requested Tenant B's invoice using Tenant A's token and received HTTP `200 OK` with Tenant B's PDF bytes.
- **Reproduction:** Available (`true`). Steps: (1) seed synthetic Tenant A and Tenant B invoices in temp SQLite DB; (2) authenticate as Tenant A; (3) call `GET /invoices/<tenant-b-id>`.
- **Recommendation:** Scope the invoice query by `tenant_id = current_user.tenant_id` in the repository layer and return `404` for cross-tenant lookups. Add a cross-tenant negative regression test.

### `BLINDCHECK-0001` — Line-item rounding drifts total by $0.01 on 3-way split
- **Severity:** `HIGH` | **Confidence:** `HIGH` | **Status:** `CONFIRMED`
- **Layer:** `MATHEMATICAL` | **Category:** `precision_rounding`
- **Location:** `src/billing.py:31-38` (`split_amount`)
- **Evidence (`differential_test`):** `split_amount(Decimal("10.00"), 3)` returned `[3.33, 3.33, 3.33]`, sum `9.99 != 10.00` (conservation invariant violated).
- **Recommendation:** Distribute integer-cent remainder deterministically (largest-remainder or explicit policy documented in contract) and add property-based conservation test (`sum(parts) == total`).

### `BLINDCHECK-0003` — Outbound webhook client lacks request timeout
- **Severity:** `MEDIUM` | **Confidence:** `MEDIUM` | **Status:** `PROBABLE`
- **Layer:** `RELIABILITY` | **Category:** `missing_timeout`
- **Location:** `src/api.py:121-125` (`emit_webhook`)
- **Evidence (`code_inspection`):** Calls `requests.post(url, json=payload)` without `timeout=`; worker threads can hang indefinitely on stalled peer.
- **Limitations:** Not reproduced with live network stall inside read-only audit window.

## Limitations

- Subagent context isolation unavailable; five layer passes ran sequentially in one session.
- Offline environment prevented dependency vulnerability scanning (`pip-audit`).

## Recommended Next Actions

1. Fix `BLINDCHECK-0002` immediately and add cross-tenant authorization tests across all invoice endpoints.
2. Fix `BLINDCHECK-0001` with exact integer-cent/Decimal remainder allocation and conservation property tests.
3. Add explicit connect/read timeout and bounded retry policy for `BLINDCHECK-0003`.
