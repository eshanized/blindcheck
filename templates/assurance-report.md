# BLINDCHECK Software Assurance Report — `<PROJECT-NAME>`

- **Report ID:** `<REPORT-ID>`
- **Generated at:** `<ISO-8601 UTC>`
- **Repository:** `<root_path>` (Revision: `<commit or N/A>`, Branch: `<branch or N/A>`, Dirty: `<true|false|N/A>`)
- **Mode / Scope:** `<mode>` — `<targets>` (`<targeted|standard|deep>`)
- **Read-only audit:** `true`
- **Independent plan frozen before inspection:** `true | false`
- **Isolated subagents used:** `true | false`
- **Verification contract:** `<CONTRACT-ID or N/A>`

## Verdict: `<VERIFIED | PARTIALLY_VERIFIED | FAILED | BLOCKED | NOT_APPLICABLE>`

> `<Concise rationale grounded in scope, evidence, findings, and limitations. Never equate VERIFIED with defect-free.>`

## Executive Overview

`<Brief summary of what was audited, top-line risk, and immediate findings (put CRITICAL/HIGH upfront).>`

## Discovery Summary

- **Completeness:** `<complete|incomplete>` (Confidence: `<HIGH|MEDIUM|LOW>`)
- **Languages:** `<languages>`
- **Technologies / frameworks:** `<technologies>`
- **Inventory:** `<first_party_files>` first-party, `<excluded_files>` excluded, `<unknown_files>` unknown, `<subproject_count>` subproject(s)
- **Risk distribution:** CRITICAL: `<n>` | HIGH: `<n>` | MEDIUM: `<n>` | LOW: `<n>` | INFO: `<n>`

### Excluded Files & Reasons

| Path | Reason |
|---|---|
| `<path>` | `<reason>` |

## Five-Layer Summary

| Layer | Verdict | Key Checks Performed | Gaps |
|---|---|---|---|
| Mathematical & Logical | `<verdict>` | `<checks>` | `<gaps>` |
| Functional & Behavioral | `<verdict>` | `<checks>` | `<gaps>` |
| Security & Trust | `<verdict>` | `<checks>` | `<gaps>` |
| Reliability & Concurrency | `<verdict>` | `<checks>` | `<gaps>` |
| Architectural & Integration | `<verdict>` | `<checks>` | `<gaps>` |

### Layer Narratives

- **Engineering Overview:** `<summary>`
- **Mathematical & Logical:** `<summary>`
- **Functional & Behavioral:** `<summary>`
- **Security & Trust:** `<summary>`
- **Reliability & Concurrency:** `<summary>`
- **Architectural & Integration:** `<summary>`

## Findings

*(Ordered `CRITICAL` → `HIGH` → `MEDIUM` → `LOW` → `INFO`.)*

`<Insert findings using templates/finding.md>`

## Tool Execution Records

| Tool | Version | Command | Exit | Completed | Limitations |
|---|---|---|---|---|---|
| `<tool>` | `<version>` | `<command>` | `<code>` | `<true|false>` | `<notes>` |

## Unresolved Requirements

- `<item>`

## Verification Gaps

- `<missing tool, untested path, unexecuted check>`

## Limitations

- `<environmental, scope, isolation, heuristic limits>`

## Recommended Next Actions

1. `<highest-priority action>`
