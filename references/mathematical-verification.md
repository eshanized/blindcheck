# Layer 1: Mathematical & Logical Correctness

> **Critical Rule:** An AI-generated mathematical explanation is **not proof**. For high-impact calculations, require an independently derived reference, executable oracle, differential test, formal argument, or trusted external standard. Never claim a property is formally proven when it was only inspected.

## 1. What to Examine

- Formulas, equations, scoring, ranking, pricing, accounting, billing, and tax math.
- Integer arithmetic: signed/unsigned mismatch, overflow, underflow, truncation, division by zero, modulo with negative operands.
- Floating-point arithmetic: precision loss, catastrophic cancellation, NaN/Inf propagation, equality comparisons, accumulation order, non-associativity, rounding modes (banker's vs. half-up vs. truncation).
- Fixed-point / decimal conversions and unit mismatches (ms vs. s, bytes vs. bits, radians vs. degrees, cents vs. dollars).
- Boundary conditions: empty sets, single element, zero, negative, `INT_MIN`/`INT_MAX`, leap years, DST transitions, epoch boundaries, Unicode code points vs. bytes/graphemes.
- Algorithmic complexity: accidental $O(n^2)$ or exponential backtracking (ReDoS), pathological hash/sort inputs.
- Statistical & probabilistic calculations: bias, variance denominators ($n$ vs. $n-1$), numerical stability (log-sum-exp), independence assumptions, PRNG bias (modulo bias), percentile interpolation.
- Resource/token/quota accounting: conservation invariants (sum of parts equals whole), rounding remainder drift.
- State machines: unreachable states, missing transitions, illegal transitions, terminal-state exits, non-determinism.
- Boolean logic: De Morgan errors, short-circuit side effects, precedence bugs, vacuous truths, contradictory guards.
- Recursion & optimization: base cases, termination measures, stack depth, convergence criteria, local vs. global optima.
- Cryptographic math assumptions: nonce uniqueness, constant-time comparisons, key/IV lengths, padding/mac ordering (use vetted libraries — never roll custom crypto).

## 2. Verification Techniques

| Technique | When to Use | Evidence Produced |
|---|---|---|
| Independent formula derivation | Always for non-trivial math | Side-by-side comparison vs. authoritative standard/spec |
| Preconditions / postconditions / invariants | Stateful & algorithmic code | Checked assertions / contract matrix |
| Boundary value enumeration | Loops, slices, dates, numeric parsing | Executed edge-case test results |
| Property-based testing (e.g., Hypothesis, proptest, fast-check) | Algebraic laws (commutativity, associativity, idempotence, round-trip, monotonicity, conservation) | Seeded property-test run & counterexample if failed |
| Differential testing | Custom algorithm with trusted reference (e.g., exact `Decimal`/arbitrary-precision reference, stdlib oracle) | Divergence table on generated/edge inputs |
| Metamorphic testing | No closed-form oracle (ML ranking, search, simulation, transforms) | Violation of invariant relation under input transformation |
| Numerical stability checks | Floating-point aggregations, solvers, statistics | Condition/error bound test against high-precision reference |
| Asymptotic & worst-case analysis | Parsers, regexes, sorting, graph algorithms | Complexity proof sketch + adversarial input timing |
| Mutation testing (e.g., Stryker, cargo-mutants, mutmut) | Assessing whether tests catch subtle logic flips (`<` vs `<=`, `+` vs `-`) | Surviving mutants report |
| Formal / symbolic methods (SMT, Z3, Kani, TLA+, Lean) | High-assurance invariants, protocol logic | Tool-checked proof artifact (never hand-waved prose) |

## 3. Common Failure Modes

- Comparing floats with `==` instead of tolerance or exact decimal representation.
- Checking `a + b > MAX` after overflow has already wrapped or invoked UB.
- Rounding line items independently without conserving the total.
- Using `len()` on UTF-8 bytes when character/grapheme count is required.
- Confusing inclusive `[a, b]` and half-open `[a, b)` intervals.
- Assuming monotonic wall-clock time (`time.time()` instead of monotonic clock for durations).
- Off-by-one errors in sliding windows, pagination, and binary search midpoints (`(lo + hi) / 2` overflow).

## 4. Red-Flag Claims to Reject

- "Looks mathematically sound" without executing edge/differential checks.
- "Tests pass" when tests only re-encode the same formula as the implementation (tautological oracle).
- "Proven correct" without a checked formal proof or exhaustive verification over a bounded domain.
