#!/usr/bin/env python3
"""Deterministic benchmark scorer for BLINDCHECK opt-in LLM evaluation suites.

Compares validated BLINDCHECK JSON assurance reports against a curated ground-truth
JSON manifest and reports precision, recall, F1, false-confirmed rate, and
per-layer detection counts. Standard-library only.

NOTE: Scoring deterministic fixture labels does NOT prove recall on unseen
real-world codebases. It only measures performance on the declared suite.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _finding_matches(finding: dict[str, Any], expected: dict[str, Any]) -> bool:
    """Match a reported finding against a ground-truth defect specification."""
    if finding.get("status") in {"FALSE_POSITIVE"}:
        return False
    exp_file = expected["file"].replace("\\", "/").lstrip("./")
    got_file = str(finding.get("location", {}).get("file", "")).replace("\\", "/").lstrip("./")
    if got_file != exp_file and not got_file.endswith("/" + exp_file):
        return False

    if expected.get("layer") and finding.get("layer") != expected["layer"]:
        cross = finding.get("cross_layers") or []
        if expected["layer"] not in cross:
            return False

    haystack = " ".join([
        str(finding.get("category", "")),
        str(finding.get("title", "")),
        str(finding.get("description", "")),
    ]).lower()
    keywords = [str(k).lower() for k in expected.get("keywords", [])]
    return not keywords or any(kw in haystack for kw in keywords)


def score_benchmark(ground_truth: dict[str, Any], reports: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Score a mapping of {fixture_name: assurance_report_dict} against ground truth."""
    total_expected = 0
    true_positives = 0
    false_positives = 0
    false_negatives = 0
    false_confirmed = 0
    per_layer: dict[str, dict[str, int]] = {}
    case_results: list[dict[str, Any]] = []

    for case in ground_truth.get("cases", []):
        name = case["fixture"]
        expected_defects: list[dict[str, Any]] = case.get("expected_defects", [])
        report = reports.get(name)
        findings = [f for f in (report.get("findings", []) if report else []) if f.get("status") != "FALSE_POSITIVE"]

        matched_expected: set[str] = set()
        matched_findings: set[int] = set()

        for exp in expected_defects:
            layer = str(exp.get("layer", "UNKNOWN"))
            bucket = per_layer.setdefault(layer, {"expected": 0, "matched": 0})
            bucket["expected"] += 1
            total_expected += 1
            hit = False
            for idx, f in enumerate(findings):
                if idx in matched_findings:
                    continue
                if _finding_matches(f, exp):
                    matched_expected.add(exp["id"])
                    matched_findings.add(idx)
                    bucket["matched"] += 1
                    true_positives += 1
                    hit = True
                    break
            if not hit:
                false_negatives += 1

        unmatched_confirmed = 0
        for idx, f in enumerate(findings):
            if idx not in matched_findings:
                false_positives += 1
                if f.get("status") == "CONFIRMED":
                    false_confirmed += 1
                    unmatched_confirmed += 1

        case_results.append({
            "fixture": name,
            "report_present": report is not None,
            "expected": len(expected_defects),
            "matched": len(matched_expected),
            "missed_ids": [e["id"] for e in expected_defects if e["id"] not in matched_expected],
            "extra_findings": len(findings) - len(matched_findings),
            "unmatched_confirmed": unmatched_confirmed,
        })

    precision = (true_positives / (true_positives + false_positives)) if (true_positives + false_positives) else 0.0
    recall = (true_positives / total_expected) if total_expected else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    confirmed_total = sum(
        1
        for rep in reports.values()
        for f in rep.get("findings", [])
        if f.get("status") == "CONFIRMED"
    )
    false_confirmed_rate = (false_confirmed / confirmed_total) if confirmed_total else 0.0

    return {
        "benchmark_version": ground_truth.get("version", "1.0.0"),
        "note": "Scores reflect only the supplied fixtures and reports; they do not guarantee defect recall on unseen codebases.",
        "summary": {
            "total_expected": total_expected,
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "false_confirmed_count": false_confirmed,
            "false_confirmed_rate": round(false_confirmed_rate, 4),
        },
        "per_layer": per_layer,
        "cases": case_results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score BLINDCHECK JSON reports against a benchmark ground-truth manifest.")
    parser.add_argument("ground_truth", help="Path to benchmarks/ground-truth.json.")
    parser.add_argument("reports_dir", help="Directory containing <fixture>.json assurance reports.")
    parser.add_argument("--output", "-o", help="Write JSON score output to file (stdout if omitted).")
    args = parser.parse_args(argv)

    gt_path = Path(args.ground_truth)
    rdir = Path(args.reports_dir)
    if not gt_path.is_file() or not rdir.is_dir():
        print("Error: ground_truth must be a file and reports_dir must be a directory.", file=sys.stderr)
        return 2

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    reports: dict[str, dict[str, Any]] = {}
    for case in gt.get("cases", []):
        rpath = rdir / f"{case['fixture']}.json"
        if rpath.is_file():
            reports[case["fixture"]] = json.loads(rpath.read_text(encoding="utf-8"))

    result = score_benchmark(gt, reports)
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
