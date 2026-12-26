# BLINDCHECK — Universal Independent Software Assurance Skill

**BLINDCHECK** is a portable, tool-agnostic, read-only-by-default software assurance skill built on the open [Agent Skills specification](https://agentskills.io/specification) for any Agent Skills-compatible coding agent (with optional Claude Code CLI subagents and read-only hook templates).

> **Core Principle:** Do not trust the implementation's own explanation of correctness. Independently derive expected behavior, examine the implementation, and establish correctness through reproducible evidence.

---

## Why Ordinary AI Code Review Is Insufficient

Typical AI code review reads a diff and immediately critiques what it sees. That creates three predictable failures:

1. **Confirmation bias** — reviewing the implementation's own explanation and builder tests repeats the same flawed assumptions.
2. **Speculation disguised as bugs** — plausible-looking code patterns get reported as "confirmed vulnerabilities" without checking guards or reproducing them.
3. **Single-layer blind spots** — surface style or local syntax review misses mathematical drift, concurrency/cancellation bugs, and cross-component integration failures.

BLINDCHECK separates **requirement analysis → frozen independent verification plan → implementation inspection → tool execution → finding reproduction → cross-layer correlation → validated report**.

## Five Assurance Layers

| Layer | Focus | Guide |
|---|---|---|
| **1. Mathematical & Logical** | Formulas, precision, overflow, bounds, invariants, state machines, complexity, crypto assumptions | [references/mathematical-verification.md](references/mathematical-verification.md) |
| **2. Functional & Behavioral** | Contracts, business logic, error handling, validation, serialization, CLI semantics, compatibility | [references/functional-verification.md](references/functional-verification.md) |
| **3. Security & Trust** | Threat modeling, authn/authz, injection, path traversal, secrets, supply chain, OWASP ASVS 5.0 (where applicable), AI prompt/tool injection | [references/security-verification.md](references/security-verification.md) |
| **4. Reliability & Concurrency** | Races, deadlocks, atomicity, cancellation, timeouts, retries, idempotency, leaks, crash consistency | [references/reliability-verification.md](references/reliability-verification.md) |
| **5. Architectural & Integration** | Boundaries, contracts, shared state, config propagation, migrations, lifecycle mismatches, drift | [references/architectural-verification.md](references/architectural-verification.md) |

## Quick Start

### Install via skills.sh (`npx skills`)

Once published to a public GitHub repository:

```bash
# Install for your agent(s) (universal .agents/skills/ or agent-specific symlink/copy)
npx skills add eshanized/blindcheck

# Target Claude Code specifically (copy mode)
npx skills add eshanized/blindcheck --skill blindcheck -a claude-code --copy
```

To test locally before pushing:

```bash
npx skills add /path/to/blindcheck --list
npx skills add /path/to/blindcheck --skill blindcheck -a claude-code --copy
```

### Install Manually (Any Agent Skills-Compatible Host)

```bash
# Universal path (or replace .agents/skills with your host's documented skills directory, e.g. .claude/skills)
mkdir -p .agents/skills
git clone https://github.com/eshanized/blindcheck.git .agents/skills/blindcheck
# Or copy this directory directly into <project>/.agents/skills/blindcheck/
```

See [docs/installation.md](docs/installation.md) for user-level installs, Claude Code-specific paths, and optional isolated subagents/hooks.

### Example Invocations

```text
/blindcheck
/blindcheck audit src/
/blindcheck file src/algorithm.py
/blindcheck changes
/blindcheck security
/blindcheck mathematical
/blindcheck deep
```

*(These represent intended skill invocation patterns. Host agents route `/blindcheck` to `SKILL.md`; see [docs/usage.md](docs/usage.md).)*

## Deterministic Helper Scripts (Zero External Dependencies)

All helper scripts use **Python 3.9+ standard library only** (core skill still works without Python):

| Script | Purpose |
|---|---|
| `scripts/discover.py` | Read-only static codebase discovery, `--changed-since` git diff scoping, monorepo/subproject detection, misleading-metadata & obfuscated prompt-injection warnings, multi-category risk classification |
| `scripts/probe-tools.py` | Safe read-only probe of locally installed compilers, linters, scanners, sanitizers, and fuzzers (never installs tools) |
| `scripts/redact.py` | Vendor-pattern + Shannon-entropy secret redaction and detection (`--check`) |
| `scripts/validate-report.py` | Extended Draft 2020-12 schema subset + semantic assurance validation (evidence gates, verdict integrity, duplicate IDs, `$ref` containment, secret-leak checks) |
| `scripts/export-sarif.py` | Exports validated, redacted `assurance-report.json` to OASIS SARIF 2.1.0 |
| `scripts/provenance.py` | SHA-256 snapshot/verify tracker for safe incremental evidence reuse across file, config, and tool-version changes |
| `scripts/score-benchmark.py` | Deterministic precision/recall/F1/false-confirmed-rate scorer for opt-in benchmark suites (`benchmarks/`) |
| `scripts/validate-skill.py` | Validates `SKILL.md` frontmatter, directory name match, internal links, JSON schemas, Python compilation, and Claude Code agent frontmatter |

## Adapter Coverage

BLINDCHECK distinguishes honestly between explicit, partial, and generic fallback coverage:

- **Languages (`explicitly_supported`):** Rust, Python, Go, TypeScript, JavaScript, C, C++, Java, Shell.
- **Languages (`partially_supported`):** Kotlin, Swift, C#, PHP, Ruby *(full 5-layer checklists & fixtures included; native compilers not installed in this workspace)*.
- **Languages (`generic_fallback`):** All other/unknown languages via [adapters/languages/generic.md](adapters/languages/generic.md).
- **Architectures (`explicitly_supported`):** Web, Backend APIs, CLI, Distributed Systems, Databases, Infrastructure/IaC, AI Applications & Agents.
- **Architectures (`partially_supported`):** Desktop, Mobile, Embedded, Operating Systems.

## Testing & Verification

```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate-skill.py
```

See [docs/examples/sample-report.md](docs/examples/sample-report.md) for a sample assurance report, [docs/architecture.md](docs/architecture.md) for system design, and [docs/limitations.md](docs/limitations.md) for honest boundaries.

> **Important:** BLINDCHECK provides **evidence-based software assurance within a declared scope**, never an unconditional guarantee that software is defect-free or mathematically proven unless checked by a formal verification tool.

## Contributing & Security

- Contributions: [CONTRIBUTING.md](CONTRIBUTING.md)
- Security policy: [SECURITY.md](SECURITY.md)
- License: [MIT](LICENSE)
