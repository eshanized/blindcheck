# Known Limitations

BLINDCHECK eliminates every engineering gap that can be solved deterministically inside this repository (SARIF 2.1.0 export, safe `--changed-since` diff scoping, SHA-256 incremental provenance, expanded Draft 2020-12 JSON Schema keywords, entropy-based secret redaction, obfuscated prompt-injection detection, CI workflow, benchmark scorer, and 16 fixture repositories).

What remains below are **genuine epistemic and environmental boundaries** that no skill or static script can eliminate by code alone:

## 1. Fundamental Assurance Boundaries

- **`VERIFIED` is not mathematical proof:** It means all applicable checks within the declared scope passed with sufficient evidence and zero unresolved material findings. Formal proof claims require checked artifacts from tools such as Kani, CBMC, Z3, TLA+, or Lean.
- **Model-dependent audit effectiveness:** Unit tests verify BLINDCHECK's deterministic tooling, schemas, redaction, hook guard, SARIF export, provenance tracker, and benchmark scorer. The opt-in harness in `benchmarks/` measures LLM precision/recall on synthetic fixtures when you run a host agent against them, but cannot guarantee defect recall on unseen production codebases.
- **Single-context fallback:** When the host agent does not support isolated subagents, sequential layer passes share one context window, reducing context isolation.

## 2. Inherent Heuristic Boundaries

- **File responsibility classification (`scripts/discover.py`):** Path, manifest, and regex signals can misclassify unusual layouts or dynamic dispatch. High-risk audits should confirm risk tiers manually.
- **Secret redaction (`scripts/redact.py`):** Combines specific vendor patterns with Shannon-entropy assignment checks, reducing exposure risk significantly. It still cannot guarantee zero false negatives for arbitrary binary, encrypted, split, or proprietary secret formats.
- **Prompt-injection detection (`scripts/discover.py`):** Flags direct override phrasing, verdict tampering, exfiltration commands, hidden HTML comments, and zero-width Unicode obfuscation — and produces expected warnings on security documentation discussing those phrases (such as BLINDCHECK's own docs). Novel semantic or multi-turn prompt injections cannot be exhaustively detected by static regexes alone.

## 3. Environment-Specific Verification Gaps

- **Live Claude Code CLI not installed here:** `claude` is not present in this workspace, so Claude Code skill loading and live hook invocation are validated against published specifications and deterministic unit tests of `readonly-guard.py` rather than an interactive `claude` session.
- **Uninstalled language toolchains:** `java`/`javac` are installed and verified locally against `tests/fixtures/java-project` (promoting Java to `explicitly_supported`). `kotlinc`, `swiftc`, `dotnet`, `php`, and `ruby` are not installed in this workspace, so Kotlin, Swift, C#, PHP, and Ruby adapters remain honestly marked `partially_supported` despite having complete 5-layer checklists and fixture projects.
- **Hardware & kernel targets:** Embedded and Operating Systems adapters now include QEMU/KVM/KUnit isolation checklists, but real-time timing, silicon errata, DMA/IOMMU hardware behavior, and physical fault injection still require dedicated target hardware or isolated VM labs.
- **External hosts:** Additional non-Claude Agent Skills hosts (beyond the portable `agentskills.io` contract) have not been runtime-tested here.
