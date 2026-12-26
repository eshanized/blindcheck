# Verification Tool Capability Registry

BLINDCHECK is tool-agnostic: it discovers and reuses existing local tools via `scripts/probe-tools.py` rather than duplicating compilers, linters, scanners, or test runners.

## Usage

```bash
python3 scripts/probe-tools.py
python3 scripts/probe-tools.py --ecosystem Python --ecosystem Rust
```

## Guardrails

- **Never auto-install missing tools.** Record unavailable capabilities as verification gaps.
- **Never run cloud/external upload scanners** without explicit user authorization.
- **Never target external production hosts** without explicit user authorization.
- **Record every invocation** using `schemas/tool-execution.schema.json` (name, version, command, timestamp, exit status, redacted excerpt, files examined, completed flag, limitations).

## Capability Matrix

| Category | Representative Tools | Primary Layers | Notes |
|---|---|---|---|
| Compilers & build checks | `rustc`, `cargo`, `go`, `gcc`, `g++`, `clang`, `javac`, `dotnet`, `tsc` | L1, L2, L5 | Prefer syntax-only or temp build dir (`--target-dir`, `-o /tmp/...`) |
| Linters & type checkers | `ruff`, `mypy`, `pyright`, `eslint`, `golangci-lint`, `clang-tidy`, `cppcheck`, `shellcheck`, `clippy` | L1, L2, L3, L5 | Check flags do not auto-fix (`--fix` forbidden in read-only audits) |
| Test runners | `pytest`, `unittest`, `go test`, `cargo test`, `vitest`/`jest`, `dotnet test`, `phpunit`, `rspec` | L1, L2, L4, L5 | Inspect tests first for safety/network side effects |
| Property-based testing | `hypothesis` (Python), `proptest` (Rust), `fast-check` (TS/JS), `jqwik` (JVM), `FsCheck` (.NET) | L1, L2 | Record random seed for reproducible counterexamples |
| Fuzzing | `libFuzzer`, `AFL++`, `go test -fuzz`, `cargo-fuzz`, `atheris` | L1, L2, L3, L4 | Always bound duration (`-max_total_time` / `-fuzztime`) in temp corpus dir |
| Mutation testing | `stryker` (JS/TS/.NET), `cargo-mutants` (Rust), `mutmut` (Python), `PIT` (Java), `Infection` (PHP) | L1, L2 | Use selectively on high-risk modules; can be CPU-intensive |
| Sanitizers & race detectors | ASan/UBSan/MSan/TSan (`clang`/`gcc`), `go test -race`, `valgrind`, `miri`, `jcstress` | L1, L3, L4 | Require executable test paths covering suspected code |
| SAST / security analysis | `semgrep`, `codeql`, `bandit`, `gosec`, `brakeman`, `phpstan`/`psalm` | L3 | Verify findings to eliminate false positives before `CONFIRMED` |
| SCA / dependency audit | `osv-scanner`, `trivy`, `govulncheck`, `cargo-audit`, `pip-audit`, `npm audit`, `bundle-audit`, `composer audit` | L3, L5 | Network advisory fetches require awareness/authorization |
| Secret scanning | `gitleaks`, `trufflehog`, `scripts/redact.py --check` | L3 | Never echo raw matched values in reports |
| IaC & container scanning | `trivy`, `hadolint`, `checkov`, `tfsec`, `actionlint`, `kubeconform` | L3, L5 | Read-only static manifest evaluation |
| Formal verification | `kani` (Rust), `CBMC` (C), `Z3`/SMT, `TLA+`, `Lean` | L1, L4 | Only claim "formally proven" when checked tool artifact succeeds |

## Extending the Registry

1. Add a tuple entry `(tool_name, binary, version_args, category, ecosystems)` to `TOOL_CATALOG` in `scripts/probe-tools.py` using only harmless, read-only version flags.
2. Document safe invocation flags, layer mapping, and limitations in the table above.
3. Re-run `python3 -m unittest tests/test_probe_tools.py` and `python3 scripts/validate-skill.py`.
