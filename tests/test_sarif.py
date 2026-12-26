"""Tests for scripts/export-sarif.py."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
_spec = importlib.util.spec_from_file_location("export_sarif", SCRIPTS / "export-sarif.py")
export_sarif = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(export_sarif)

from tests.test_schemas import _sample_finding, _sample_report


class TestSarifExport(unittest.TestCase):
    def test_valid_report_exports_sarif_2_1_0(self) -> None:
        f_hi = _sample_finding(fid="BLINDCHECK-0001", severity="HIGH", status="CONFIRMED", layer="MATHEMATICAL")
        f_hi["related_locations"] = [{"file": "tests/test_billing.py", "start_line": 4, "end_line": 6, "role": "Weak test"}]
        f_fp = _sample_finding(fid="BLINDCHECK-0002", severity="LOW", status="FALSE_POSITIVE", layer="FUNCTIONAL")
        report = _sample_report([f_hi, f_fp], verdict="FAILED")
        report["project"]["revision"] = "abc123def456"
        report["project"]["branch"] = "main"

        sarif = export_sarif.convert_report_to_sarif(report)
        self.assertEqual(sarif["version"], "2.1.0")
        self.assertEqual(len(sarif["runs"]), 1)
        run = sarif["runs"][0]
        # False positives excluded from exported SARIF results
        self.assertEqual(len(run["results"]), 1)
        res = run["results"][0]
        self.assertEqual(res["level"], "error")
        self.assertEqual(res["ruleId"], "BLINDCHECK/MATHEMATICAL/precision_rounding")
        self.assertEqual(res["locations"][0]["physicalLocation"]["artifactLocation"]["uri"], "src/billing.py")
        self.assertEqual(len(res["relatedLocations"]), 1)
        self.assertIn("blindcheckPrimaryLocationHash/v1", res["partialFingerprints"])
        self.assertEqual(run["versionControlProvenance"][0]["revisionId"], "abc123def456")

    def test_invalid_report_refused(self) -> None:
        bad = _sample_report([_sample_finding(severity="HIGH", status="CONFIRMED")], verdict="VERIFIED")
        bad["layer_results"]["MATHEMATICAL"]["verdict"] = "VERIFIED"
        with self.assertRaises(ValueError):
            export_sarif.convert_report_to_sarif(bad)

    def test_cli_export_file(self) -> None:
        report = _sample_report([_sample_finding()], verdict="FAILED")
        with tempfile.TemporaryDirectory() as tmp:
            in_path = Path(tmp) / "report.json"
            out_path = Path(tmp) / "report.sarif"
            in_path.write_text(json.dumps(report), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "export-sarif.py"), str(in_path), "--output", str(out_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            loaded = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["version"], "2.1.0")


import io
import runpy
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock


class TestSarifCoverage(unittest.TestCase):
    def test_import_guards_and_uri_normalization(self) -> None:
        cleaned = [p for p in sys.path if p != str(SCRIPTS)]
        with mock.patch.object(sys, "path", cleaned):
            spec = importlib.util.spec_from_file_location("export_sarif_reloaded", SCRIPTS / "export-sarif.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self.assertIn(str(SCRIPTS), sys.path)

        spec = importlib.util.spec_from_file_location("export_sarif_fail", SCRIPTS / "export-sarif.py")
        mod = importlib.util.module_from_spec(spec)
        with mock.patch.object(importlib.util, "spec_from_file_location", return_value=None):
            with self.assertRaises(RuntimeError):
                spec.loader.exec_module(mod)

        self.assertEqual(export_sarif._normalize_artifact_uri("///a\\b.py"), "a/b.py")
        self.assertEqual(export_sarif._normalize_artifact_uri(""), "unknown")

    def test_main_in_process_errors_stdout_output_and_entrypoint(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            self.assertEqual(export_sarif.main(["/nonexistent/report.json"]), 2)

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            bad_json = tdir / "bad.json"
            bad_json.write_text("{not-json", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(export_sarif.main([str(bad_json)]), 1)

            invalid_rep = _sample_report([_sample_finding(severity="HIGH", status="CONFIRMED")], verdict="VERIFIED")
            invalid_rep["layer_results"]["MATHEMATICAL"]["verdict"] = "VERIFIED"
            invalid_path = tdir / "invalid.json"
            invalid_path.write_text(json.dumps(invalid_rep), encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(export_sarif.main([str(invalid_path)]), 1)

            valid_rep = _sample_report([_sample_finding()], verdict="FAILED")
            valid_path = tdir / "valid.json"
            valid_path.write_text(json.dumps(valid_rep), encoding="utf-8")

            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                self.assertEqual(export_sarif.main([str(valid_path)]), 0)
            self.assertEqual(json.loads(out_buf.getvalue())["version"], "2.1.0")

            sarif_out = tdir / "nested" / "out.sarif"
            self.assertEqual(export_sarif.main([str(valid_path), "--output", str(sarif_out)]), 0)
            self.assertEqual(json.loads(sarif_out.read_text(encoding="utf-8"))["version"], "2.1.0")

            main_buf = io.StringIO()
            with (
                mock.patch.object(sys, "argv", [str(SCRIPTS / "export-sarif.py"), str(valid_path)]),
                redirect_stdout(main_buf),
                self.assertRaises(SystemExit) as ctx,
            ):
                runpy.run_path(str(SCRIPTS / "export-sarif.py"), run_name="__main__")
            self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
