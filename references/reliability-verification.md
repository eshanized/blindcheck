# Layer 4: Reliability & Concurrency Correctness

> **Critical Rule:** Do not assume code is thread-safe or crash-safe merely because it uses a mutex, `async`/`await`, or a transaction wrapper.

## 1. What to Examine

- **Race conditions & data races:** shared mutable state without synchronization, TOCTOU (check-then-act), non-atomic read-modify-write, torn reads/writes.
- **Deadlocks & livelocks:** inconsistent lock ordering, holding locks across blocking I/O or callbacks/awaits, re-entrant non-reentrant locks, starvation.
- **Atomicity & transaction boundaries:** multi-step updates lacking transactions, partial writes, missing rollback on exception, wrong isolation level (dirty/phantom reads, write skew).
- **Async & cancellation safety:** dropped futures/tasks leaking work, cancelled context not propagating to child subprocess/HTTP call, uncaught background task failures, event-loop blocking on sync I/O.
- **Timeouts, retries & idempotency:** missing network/lock/process timeouts, unbounded retries without backoff/jitter, retry storms, retrying non-idempotent side effects (double charge, duplicate creation).
- **Resource leaks & exhaustion:** unclosed files/sockets/DB connections/handles, unbounded queues/caches/buffers/goroutines/tasks, missing pagination limits, memory growth under sustained load.
- **Crash consistency & persistence recovery:** non-atomic file writes (missing write-to-temp + fsync + rename), corrupt checkpoint handling, partial migrations, broken WAL/replay assumptions.
- **Cache consistency:** stale reads after write, thundering herd, negative-cache poisoning, missing invalidation on error/delete.
- **Distributed coordination:** clock-skew assumptions, missing fencing tokens/leases, split-brain handling, at-least-once vs. exactly-once confusion, out-of-order messages.
- **Failure propagation & resilience:** cascading failures, missing circuit breakers/backpressure, swallow-and-continue corrupting invariants, fail-open vs. fail-closed behavior.
- **Process lifecycle & shutdown:** zombie processes, ignored `SIGTERM`/`SIGINT`, abrupt exit mid-write, missing drain period, signal-handler async-signal-safety (C/C++/POSIX).

## 2. Verification Techniques

- **Race detectors & sanitizers:** Go `-race`, C/C++ ASan/TSan/UBSan/MSan, Rust Miri / Loom / TSan, JVM jcstress.
- **Repeated / interleaved concurrency tests:** barrier-synchronized stress loops exposing check-then-act and lock ordering bugs.
- **Cancellation & timeout injection:** verify child tasks, subprocesses, sockets, and locks clean up promptly when cancelled.
- **Fault injection:** simulate I/O error, disk full, partial read/write, slow dependency, HTTP 5xx/timeout, mid-transaction crash.
- **Idempotency testing:** replay identical requests/events/migrations twice and assert identical final state.
- **Resource-bound testing:** monitor open FDs, memory, goroutines/tasks, and queue depth across repeated cycles (bounded duration).
- **Model checking (where justified):** TLA+ / Loom / state-space exploration for high-risk protocols and lock-free algorithms.

## 3. Common Failure Modes

- Calling `async` HTTP/DB client inside a mutex guard, causing deadlocks or severe contention.
- Catching generic exception/error and ignoring partial state mutation.
- Writing directly to a target config/state file instead of atomic temp-file + fsync + rename.
- Assuming a `defer`/`finally` runs on hard crash (`SIGKILL`, power loss).
- Setting retries on a POST/payment/append endpoint without an idempotency key.
- Spawning unbounded worker tasks from an unthrottled producer channel or HTTP handler.
