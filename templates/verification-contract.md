# Verification Contract: `<CONTRACT-ID>`

- **Created at:** `<ISO-8601 UTC>`
- **Frozen at:** `<ISO-8601 UTC or null>`
- **Frozen before implementation inspection:** `true | false` (never fabricate)
- **Scope / Mode:** `<target>` (`file | directory | change | pull_request | repository | layer | deep | incremental`)
- **Revision:** `<commit or null>`

## 1. Authoritative vs. Provisional Sources

| Source Type | Reference | Authority |
|---|---|---|
| `user_requirement \| issue \| design_doc \| api_spec \| public_interface \| standard \| existing_behavior \| domain_constraint` | `<reference>` | `authoritative \| provisional` |

## 2. Requirements

### `REQ-001` — `<short title>`
- **Origin:** `authoritative | inferred_provisional`
- **Layer:** `MATHEMATICAL | FUNCTIONAL | SECURITY | RELIABILITY | ARCHITECTURAL`
- **Statement:** `<expected behavior>`
- **Preconditions:** `<list>`
- **Postconditions:** `<list>`
- **Error conditions:** `<list>`
- **Acceptance criteria:** `<observable pass/fail criteria>`

## 3. Properties & Invariants

| ID | Layer | Kind | Statement | Verification Method | Oracle Source |
|---|---|---|---|---|---|
| `PROP-001` | `<layer>` | `invariant \| boundary \| security_boundary \| failure_scenario \| compatibility \| performance \| concurrency \| integration` | `<property>` | `<technique>` | `<standard / independent derivation / null>` |

## 4. Independent Verification Plan (Freeze Before Inspection)

| ID | Layer | Technique | Objective | Required Evidence | Independently Derived |
|---|---|---|---|---|---|
| `PLAN-001` | `<layer>` | `<technique>` | `<what is checked>` | `<evidence type>` | `true \| false` |

## 5. Ambiguities & Unresolved Assumptions

| ID | Description | Impact | Assumption If Proceeding |
|---|---|---|---|
| `AMB-001` | `<missing or conflicting requirement>` | `<effect on audit>` | `<assumption or null>` |
