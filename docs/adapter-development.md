# Adapter Development Guide

Adapters let BLINDCHECK support diverse languages and architectures without cluttering `SKILL.md` or coupling the core methodology to one ecosystem.

## Adapter Structure

### Language Adapter (`adapters/languages/<lang>.md`)

Include:

1. **Support status:** honestly pick `explicitly_supported` or `partially_supported`.
2. **Identification:** manifests, lockfiles, extensions, config files.
3. **Common failure modes:** concrete language-specific bugs (not generic truisms).
4. **Static & dynamic tools:** compilers, linters, type checkers, SAST, SCA, property-based, fuzzing, mutation, sanitizers.
5. **Recommended commands:** safe read-only or temp-dir invocations (never auto-fix or auto-download).
6. **Layer focus:** how Layers 1–5 apply specifically to the ecosystem.
7. **Known limitations:** what static inspection or missing toolchains cannot prove.

### Architecture Adapter (`adapters/architectures/<arch>.md`)

Include support status, detection signals, primary risk focus per relevant layer, verification techniques, and known limitations.

## Wiring Into Discovery & Tool Probing

1. Add extension/manifest mappings in `scripts/discover.py` (`LANGUAGE_BY_EXT`, `MANIFEST_INFO`, `ADAPTER_MAP`).
2. Add read-only version probes to `TOOL_CATALOG` in `scripts/probe-tools.py`.
3. Add or extend unit tests in `tests/test_discovery.py` and `tests/test_probe_tools.py`.
4. Run `python3 -m unittest discover -s tests -v` and `python3 scripts/validate-skill.py`.
