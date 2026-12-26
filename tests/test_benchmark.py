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


import io
import runpy
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock


class TestBenchmarkCoverage(unittest.TestCase):
    def test_finding_matches_false_positive_and_cross_layer(self) -> None:
        fp = _sample_finding(status="FALSE_POSITIVE", file="src/a.py")
        self.assertFalse(score_benchmark._finding_matches(fp, {"file": "src/a.py"}))

        cross = _sample_finding(layer="FUNCTIONAL", status="CONFIRMED", file="pkg/src/a.py")
        cross["cross_layers"] = ["SECURITY"]
        cross["title"] = "SQL injection"
        self.assertTrue(score_benchmark._finding_matches(cross, {"file": "src/a.py", "layer": "SECURITY", "keywords": ["sql"]}))
        self.assertFalse(score_benchmark._finding_matches(cross, {"file": "src/a.py", "layer": "RELIABILITY", "keywords": ["sql"]}))

    def test_main_in_process_branches_and_entrypoint(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            self.assertEqual(score_benchmark.main(["/nonexistent/gt.json", "/nonexistent/dir"]), 2)

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            gt_path = tdir / "gt.json"
            rdir = tdir / "reports"
            rdir.mkdir()
            gt = {
                "version": "1.0.0",
                "cases": [
                    {"fixture": "demo", "expected_defects": [{"id": "D1", "file": "src/a.py", "layer": "MATHEMATICAL", "keywords": ["round"]}]},
                    {"fixture": "missing_report", "expected_defects": []},
                ],
            }
            gt_path.write_text(json.dumps(gt), encoding="utf-8")
            rep = _sample_report([_sample_finding(fid="BLINDCHECK-0001", layer="MATHEMATICAL", status="CONFIRMED", file="src/a.py")], verdict="FAILED")
            (rdir / "demo.json").write_text(json.dumps(rep), encoding="utf-8")

            stdout_buf = io.StringIO()
            with redirect_stdout(stdout_buf):
                self.assertEqual(score_benchmark.main([str(gt_path), str(rdir)]), 0)
            self.assertEqual(json.loads(stdout_buf.getvalue())["summary"]["true_positives"], 1)

            out_file = tdir / "score.json"
            self.assertEqual(score_benchmark.main([str(gt_path), str(rdir), "--output", str(out_file)]), 0)
            self.assertEqual(json.loads(out_file.read_text(encoding="utf-8"))["summary"]["true_positives"], 1)

            main_buf = io.StringIO()
            with (
                mock.patch.object(sys, "argv", [str(SCRIPTS / "score-benchmark.py"), str(gt_path), str(rdir)]),
                redirect_stdout(main_buf),
                self.assertRaises(SystemExit) as ctx,
            ):
                runpy.run_path(str(SCRIPTS / "score-benchmark.py"), run_name="__main__")
            self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
