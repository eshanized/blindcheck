# Risk-Based File Classification

## 1. Principle

Verification effort must match **failure impact, trust-boundary exposure, and algorithmic complexity** — not file count or extension alone.

Do **not** classify files solely by extension. Combine:

1. Path and directory role (e.g., `auth/`, `crypto/`, `migrations/`, `tests/`, `docs/`).
2. Manifest and project context (library vs. web service vs. CLI vs. embedded).
3. Static content signals (e.g., SQL execution, subprocess calls, lock primitives, floating-point math, JWT parsing, prompt construction).

A single file frequently belongs to **multiple categories** (e.g., `api/payment.py` may be `api`, `authentication_authorization`, `mathematical_computation`, and `database_access`).

## 2. Responsibility Categories

- `core_business_logic`
- `algorithms`
- `mathematical_computation`
- `authentication_authorization`
- `cryptography`
- `input_parsing`
- `serialization`
- `persistence`
- `database_access`
- `network_communication`
- `process_management`
- `filesystem_access`
- `ui_presentation`
- `configuration`
- `build_release`
- `infrastructure`
- `ai_agent_orchestration`
- `tests`
- `documentation`
- `generated`
- `vendor`
- `unknown`

## 3. Risk Levels

| Level | Criteria | Default Depth |
|---|---|---|
| `CRITICAL` | Cryptography, authentication/authorization, privilege boundaries, payment/accounting math, kernel/embedded safety logic, command execution with untrusted input | Deep multi-layer verification + independent oracle/reproduction |
| `HIGH` | Input parsing, deserialization, DB access, network handlers, filesystem access, concurrency/locking, core business logic, migrations, CI/CD release scripts, AI tool execution | Standard-to-deep verification across impacted layers |
| `MEDIUM` | Standard feature code, configuration, serialization helpers, UI logic handling untrusted data, integration glue | Standard verification |
| `LOW` | Pure static presentation, non-critical developer helpers, tests (still reviewed for weak assertions/oracle quality when relevant) | Light verification |
| `INFO` | Documentation, comments, non-executable metadata | Context only (check for misleading claims or prompt injection) |

## 4. Risk-Based Verification Matrix

Depth tokens: `DEEP`, `STANDARD`, `LIGHT`, `SKIP` (never skip all layers without recording an explicit exclusion reason).

| File Category | MATHEMATICAL | FUNCTIONAL | SECURITY | RELIABILITY | ARCHITECTURAL |
|---|---|---|---|---|---|
| `cryptography` | DEEP | STANDARD | DEEP | STANDARD | STANDARD |
| `authentication_authorization` | LIGHT | DEEP | DEEP | STANDARD | DEEP |
| `mathematical_computation` | DEEP | DEEP | STANDARD | LIGHT | LIGHT |
| `algorithms` | DEEP | DEEP | LIGHT | STANDARD | LIGHT |
| `input_parsing` | STANDARD | DEEP | DEEP | STANDARD | LIGHT |
| `serialization` | LIGHT | DEEP | DEEP | STANDARD | STANDARD |
| `database_access` | LIGHT | DEEP | DEEP | DEEP | DEEP |
| `persistence` | LIGHT | DEEP | STANDARD | DEEP | STANDARD |
| `network_communication` | LIGHT | DEEP | DEEP | DEEP | DEEP |
| `process_management` | LIGHT | STANDARD | DEEP | DEEP | STANDARD |
| `filesystem_access` | LIGHT | STANDARD | DEEP | STANDARD | LIGHT |
| `ai_agent_orchestration` | LIGHT | DEEP | DEEP | STANDARD | DEEP |
| `core_business_logic` | STANDARD | DEEP | STANDARD | STANDARD | STANDARD |
| `infrastructure` | SKIP | STANDARD | DEEP | STANDARD | DEEP |
| `build_release` | SKIP | STANDARD | DEEP | LIGHT | STANDARD |
| `configuration` | SKIP | STANDARD | STANDARD | STANDARD | STANDARD |
| `ui_presentation` | SKIP | STANDARD | STANDARD | LIGHT | LIGHT |
| `tests` | LIGHT | STANDARD | LIGHT | LIGHT | LIGHT |
| `documentation` | SKIP | SKIP | LIGHT | SKIP | LIGHT |
| `unknown` | LIGHT | STANDARD | STANDARD | LIGHT | STANDARD |

## 5. Accounting for Every File

Every first-party file must appear in `files[]` with:

- Assigned `categories` (one or more).
- Assigned `risk_level`.
- Explicit `risk_reasons` (never blank).
- Per-layer depth mapping.

Every excluded file (vendor, generated, build artifact, binary, symlink, unreadable) must appear in `exclusions[]` with `category` and `reason`.
