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


if __name__ == "__main__":
    unittest.main()
