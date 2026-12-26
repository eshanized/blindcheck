# Layer 5: Architectural & Integration Correctness

> **Critical Rule:** File-level correctness does **not** establish system-level correctness. Trace interactions across component boundaries to find defects that only emerge when individually sound pieces integrate.

## 1. What to Examine

- **Module boundaries & dependency direction:** layering violations, leaky abstractions, circular dependencies, tight coupling to internal details of sibling modules.
- **Cross-component contracts:** mismatched types/units/nullability/enums/error codes between caller and callee, client and server, producer and consumer, code and DB schema.
- **Data flow & transformations:** loss of precision/encoding/context across boundaries (e.g., UTF-8 ↔ UTF-16, UTC ↔ local, string ↔ int IDs, dropped correlation/tenant IDs).
- **Ownership & lifecycle mismatches:** caller freeing callee-owned memory, closed DB pool passed to background worker, shutdown order tearing down dependency before consumer.
- **Shared state & global mutables:** hidden singletons, environment-variable mutation affecting parallel tests/workers, implicit cwd dependencies.
- **Error propagation across boundaries:** internal exception details leaking to clients, HTTP 500 converted to empty 200, lost error cause/context blocking diagnosis.
- **Configuration propagation:** inconsistent defaults across dev/staging/prod/container/Helm/Terraform, ignored env vars, typoed config keys failing silently.
- **External dependencies & version compatibility:** incompatible library/protocol versions, unpinned runtime versions, deprecated API usage, ABI breaks.
- **Database integration:** schema vs. ORM/query drift, missing indexes on hot predicates/FKs, N+1 query amplification, unsafe destructive migrations, non-reversible rollbacks.
- **Build, packaging & deployment assumptions:** hard-coded paths, missing runtime assets, dev dependencies imported in production path, architecture/endianness/OS assumptions, non-reproducible builds.
- **Feature flags & migration paths:** dual-write inconsistency, dead flags, partial rollout breaking older clients.
- **Performance & scalability bottlenecks:** synchronous fan-out in request path, unbatched DB calls, large payload loading into memory, single-node lock limiting horizontal scaling.
- **Observability:** missing structured logs/metrics/traces at trust and failure boundaries (without logging secrets or PII).
- **Architectural drift & redundant implementations:** duplicate auth/validation/parsing logic diverging across modules, dead code creating false attack surface.

## 2. Verification Techniques

- **Dependency graph inspection:** detect cycles, upward imports, and unexpectedly wide blast radii.
- **Boundary tracing:** follow at least one critical end-to-end flow from entry point → validation → auth → core logic → persistence/external call → response/error handling.
- **Contract verification:** compare OpenAPI/Protobuf/JSON Schema/SQL DDL directly against producers and consumers.
- **Config cross-check:** verify every documented/env/CLI config key is actually read, validated, and propagated consistently.
- **Integration testing:** run real component integrations in isolated local environments (never production).
- **Build & artifact check:** confirm packaging/build manifests match imported modules and declared entry points (read-only or temp dir).
- **Backward-compatibility check:** diff public exports, CLI flags, config keys, wire schemas, and DB migrations against prior expectations.

## 3. High-Yield Cross-Component Defect Patterns

- Auth middleware applied to `/api/v1/*` but missed on `/api/v2/*` or GraphQL/WebSocket/admin route.
- Serializer silently drops unknown fields while validator assumes strict rejection.
- Service A uses seconds for timeout; Service B reads the same env var as milliseconds.
- Database migration adds `NOT NULL` column without default while rolling deploy runs old app instances.
- Two subsystems implement slightly different canonicalization (e.g., URL/path normalization), enabling bypass between proxy and backend.
