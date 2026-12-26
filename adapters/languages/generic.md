# Language Adapter: Generic Fallback

- **Support status:** `generic_fallback`
- **Identification:** Any language, DSL, config format, binary spec, or unknown file extension without a dedicated adapter.
- **Philosophy:** Never refuse to audit an unfamiliar language. Apply BLINDCHECK's language-independent five-layer methodology using structural reading, public interfaces, standards, and any locally available toolchain.
- **Generic inspection strategy:**
  1. **Identify syntax & execution model** — static vs. dynamic types, manual vs. managed memory, sync vs. async/concurrent, compiled vs. interpreted, declarative vs. imperative.
  2. **Trace boundaries** — entry points, external inputs, parsing, persistence, network/OS calls, privileges, errors, and outputs.
  3. **Check universal Layer 1–5 failure modes:**
     - Mathematical: boundaries, overflow/precision, division by zero, units, invariants, state transitions, complexity.
     - Functional: contracts, defaults, error propagation, malformed inputs, round-trips, backward compatibility.
     - Security: untrusted input → sensitive sink, authn/authz, path traversal, injection, secrets, crypto misuse, dependencies.
     - Reliability: shared state, timeouts, retries, idempotency, resource cleanup, partial writes, shutdown.
     - Architectural: coupling, contract mismatch, config propagation, build/deploy drift, missing verification.
  4. **Reuse available tools** — inspect README/CI/build files (without running arbitrary scripts!) to see what compilers, checkers, or tests exist, and verify safely with `scripts/probe-tools.py`.
  5. **State limitations honestly** — label language coverage as `generic_fallback` and note any missing compiler/linter/runtime verification as gaps.
