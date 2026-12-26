"""Tests for scripts/score-benchmark.py and benchmarks/ground-truth.json."""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
_spec = importlib.util.spec_from_file_location("score_benchmark", SCRIPTS / "score-benchmark.py")
score_benchmark = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(score_benchmark)

from tests.test_schemas import _sample_finding, _sample_report


class TestBenchmarkScorer(unittest.TestCase):
    def test_ground_truth_manifest_matches_real_fixtures(self) -> None:
        gt = json.loads((ROOT / "benchmarks" / "ground-truth.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(gt["cases"]), 8)
        for case in gt["cases"]:
            fdir = ROOT / "tests" / "fixtures" / case["fixture"]
            self.assertTrue(fdir.is_dir(), f"Missing fixture dir: {fdir}")
            for exp in case["expected_defects"]:
                self.assertTrue((fdir / exp["file"]).is_file(), f"Missing defect file: {fdir / exp['file']}")

    def test_precision_recall_and_false_confirmed_rate(self) -> None:
        gt = {
            "version": "1.0.0",
            "cases": [
                {
                    "fixture": "demo",
                    "expected_defects": [
                        {"id": "D1", "file": "src/a.py", "layer": "MATHEMATICAL", "keywords": ["round"]},
                        {"id": "D2", "file": "src/a.py", "layer": "SECURITY", "keywords": ["sql"]},
                    ],
                }
            ],
        }
        hit = _sample_finding(fid="BLINDCHECK-0001", layer="MATHEMATICAL", status="CONFIRMED", file="src/a.py")
        bogus = _sample_finding(fid="BLINDCHECK-0002", layer="FUNCTIONAL", status="CONFIRMED", file="src/b.py")
        bogus["title"] = "Unrelated bogus issue"
        bogus["description"] = "Nothing here"
        rep = _sample_report([hit, bogus], verdict="FAILED")

        res = score_benchmark.score_benchmark(gt, {"demo": rep})
        s = res["summary"]
        self.assertEqual(s["true_positives"], 1)
        self.assertEqual(s["false_positives"], 1)
        self.assertEqual(s["false_negatives"], 1)
        self.assertEqual(s["precision"], 0.5)
        self.assertEqual(s["recall"], 0.5)
        self.assertEqual(s["false_confirmed_count"], 1)
        self.assertEqual(s["false_confirmed_rate"], 0.5)


if __name__ == "__main__":
    unittest.main()
