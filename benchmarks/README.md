# BLINDCHECK Opt-In Evaluation Benchmark Suite

This directory provides a **separate, opt-in** evaluation harness for measuring how accurately an LLM running BLINDCHECK identifies deliberate multi-layer defects inside `tests/fixtures/`.

> **Honest Scope:** Passing `tests/` verifies BLINDCHECK's deterministic Python tooling and schemas. Scoring reports here with `scripts/score-benchmark.py` measures performance **only** on these synthetic fixtures — it does not guarantee defect recall on unseen production repositories.

## Running an Evaluation

1. Run your host agent with BLINDCHECK against each fixture in `benchmarks/ground-truth.json` (read-only).
2. Save each validated JSON assurance report to `<reports-dir>/<fixture>.json` (e.g., `/tmp/blindcheck-eval/python-project.json`).
3. Validate every report first:
   ```bash
   for f in /tmp/blindcheck-eval/*.json; do python3 scripts/validate-report.py "$f"; done
   ```
4. Score the batch:
   ```bash
   python3 scripts/score-benchmark.py benchmarks/ground-truth.json /tmp/blindcheck-eval --output /tmp/blindcheck-score.json
   ```

Metrics reported:

- `precision`, `recall`, `f1`
- `false_confirmed_count` / `false_confirmed_rate` (penalizes promoting non-defects to `CONFIRMED`)
- `per_layer` breakdown (`MATHEMATICAL`, `FUNCTIONAL`, `SECURITY`, `RELIABILITY`, `ARCHITECTURAL`)
