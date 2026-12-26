# Layer 2: Functional & Behavioral Correctness

> **Critical Rule:** Successful compilation, linting, or type checking does **not** establish functional correctness.

## 1. What to Examine

- Feature completeness against authoritative or provisional requirements.
- Business logic rules, workflows, permissions-driven behavior, and incorrect defaults.
- Input and output contracts: schemas, types, nullability, empty values, encodings, pagination, sorting, filtering.
- Error handling: swallowed errors, wrong error codes/types, misleading messages, partial failure state, inconsistent fallback values.
- State management: stale reads, dirty state after failure, reset bugs, ordering dependencies.
- Data validation: missing bounds/format/domain checks, inconsistent client vs. server validation, permissive coercion (`"0"`, `NaN`, duplicate JSON keys).
- Serialization & deserialization: round-trip fidelity, timezone/locale handling, schema evolution, unknown fields, enum handling.
- Session & lifecycle management: creation, refresh, expiration, invalidation, logout.
- Persistence & queries: filters, joins, soft-delete leakage, uniqueness, ordering ties, transaction semantics.
- Command execution & CLI behavior: exit codes, stdout vs. stderr separation, argument parsing, quoting, interactive vs. non-interactive modes, `--dry-run`, signals.
- Event handling: duplicate events, out-of-order delivery, missing handlers, event payload evolution.
- Backward compatibility: breaking API/ABI/CLI/config/schema changes, deprecated flags, migration behavior on old data.
- Recovery behavior: graceful handling of corrupt inputs, missing files, partial configs, and restarted workflows.

## 2. Verification Techniques

- **Black-box testing:** Test observable inputs/outputs strictly from the contract without peeking at implementation branches.
- **White-box testing:** Inspect branch coverage, unreachable code, and missing `else`/default arms.
- **Boundary & negative testing:** Null, empty, whitespace, max-size, invalid enum, malformed UTF-8, duplicate keys, missing required fields.
- **State-transition testing:** Walk valid sequences AND explicitly attempt illegal transitions (e.g., cancel after finalize, double submit).
- **Contract testing:** Validate producer/consumer agreement against OpenAPI, Protobuf, JSON Schema, GraphQL, or documented CLI contracts.
- **Integration & end-to-end testing:** Exercise real component boundaries (with local/isolated fixtures, never production).
- **Property-based & differential testing:** Round-trip laws (`decode(encode(x)) == x`), idempotence, equivalence with reference behavior.
- **Historical regression testing:** Reproduce previously fixed bug classes to ensure they remain fixed.

## 3. Common Failure Modes

- Builder tests mock out the exact layer containing the bug.
- Happy-path-only tests ignore malformed, empty, or boundary inputs.
- Error branches return `200 OK`, `null`, `0`, or empty list, silently masking failures.
- Defaults silently enable surprising or unsafe behavior (e.g., unbounded query limit, disabled validation).
- Mutation of caller-owned input objects or shared mutable default arguments.
- Inconsistent pagination (missing tie-breaker column causing skipped/duplicated rows).

## 4. Oracle Quality Check

Ask for every existing test suite:

1. Does it fail if the production logic is intentionally mutated?
2. Does it assert concrete expected values from the specification rather than echoing output from the implementation?
3. Does it test failure and boundary paths, not just happy paths?
4. Are mocks faithful to real boundary behavior (errors, latency, schema)?
