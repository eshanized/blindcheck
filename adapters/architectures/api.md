# Architecture Adapter: Backend APIs

- **Support status:** `explicitly_supported`
- **Signals:** REST/OpenAPI, GraphQL, gRPC/Protobuf, HTTP routers, controllers, middleware.
- **Primary risk focus:**
  - **Security (ASVS 5.0 V4/V6/V8/V9/V10):** missing authn on new/versioned endpoints, BOLA/IDOR, mass assignment, GraphQL depth/cost DoS, SSRF, JWT/OAuth validation gaps, rate limiting, error/stack leakage.
  - **Functional:** contract drift vs. OpenAPI/Protobuf/GraphQL schema, pagination tie-breakers, idempotency keys, status code semantics, duplicate key / malformed payload handling.
  - **Reliability:** request/upstream timeouts, graceful shutdown & drain, connection-pool exhaustion, retry safety, unbounded body/response buffering.
  - **Mathematical:** quota/billing/rate-limit math, timestamp/timezone normalization, pagination offset/limit bounds.
  - **Architectural:** middleware ordering (auth before handler, CORS/body-size limits), backward-compatible schema evolution, multi-tenant context propagation.
