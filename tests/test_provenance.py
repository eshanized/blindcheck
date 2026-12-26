"""Tests for scripts/provenance.py and evidence-provenance.schema.json."""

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
_pspec = importlib.util.spec_from_file_location("provenance", SCRIPTS / "provenance.py")
provenance = importlib.util.module_from_spec(_pspec)
_pspec.loader.exec_module(provenance)

_vspec = importlib.util.spec_from_file_location("validate_report", SCRIPTS / "validate-report.py")
validate_report = importlib.util.module_from_spec(_vspec)
_vspec.loader.exec_module(validate_report)


class TestProvenance(unittest.TestCase):
    def test_snapshot_verify_fresh_and_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            src = repo / "src"
            src.mkdir()
            (src / "app.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "pyproject.toml").write_text('[project]\nname = "demo"\n', encoding="utf-8")

            snap = provenance.build_provenance(repo, ["src"], evidence_refs=["REPORT-1"], include_tools=False)
            self.assertEqual(validate_report.validate_document(snap, schema_kind="provenance"), [])

            # Fresh immediately
            res_fresh = provenance.verify_provenance(snap, check_tools=False)
            self.assertTrue(res_fresh["fresh"])
            self.assertEqual(res_fresh["status"], "FRESH")

            # Mutating source file marks stale
            (src / "app.py").write_text("x = 2\n", encoding="utf-8")
            res_mod = provenance.verify_provenance(snap, check_tools=False)
            self.assertFalse(res_mod["fresh"])
            self.assertIn("src/app.py", res_mod["modified_files"])

            # Mutating config marks stale
            (src / "app.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "pyproject.toml").write_text('[project]\nname = "demo"\nversion = "2"\n', encoding="utf-8")
            res_cfg = provenance.verify_provenance(snap, check_tools=False)
            self.assertFalse(res_cfg["fresh"])
            self.assertIn("pyproject.toml", res_cfg["config_changes"])

            # Deleting target marks missing
            (src / "app.py").unlink()
            res_del = provenance.verify_provenance(snap, check_tools=False)
            self.assertFalse(res_del["fresh"])
            self.assertIn("src/app.py", res_del["missing_files"])

    def test_tool_version_drift_marks_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "a.py").write_text("pass\n", encoding="utf-8")
            snap = provenance.build_provenance(repo, ["a.py"], ecosystems={"Python"}, include_tools=True)
            snap["tool_versions"]["python3"] = "Python 0.0.0-fake"
            res = provenance.verify_provenance(snap, check_tools=True)
            self.assertFalse(res["fresh"])
            self.assertTrue(any("tool_changed:python3" in r for r in res["reasons"]))

    def test_escape_path_rejected_and_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "ok.py").write_text("1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                provenance.build_provenance(repo, ["../outside.py"], include_tools=False)

            manifest = Path(tmp) / "prov.json"
            s = subprocess.run(
                [sys.executable, str(SCRIPTS / "provenance.py"), "snapshot", str(repo), "ok.py", "--no-tools", "-o", str(manifest)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(s.returncode, 0, s.stderr)
            self.assertEqual(validate_report.validate_document(json.loads(manifest.read_text()), "provenance"), [])

            v_ok = subprocess.run(
                [sys.executable, str(SCRIPTS / "provenance.py"), "verify", str(manifest), "--no-tools"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(v_ok.returncode, 0, v_ok.stdout)

            (repo / "ok.py").write_text("2\n", encoding="utf-8")
            v_stale = subprocess.run(
                [sys.executable, str(SCRIPTS / "provenance.py"), "verify", str(manifest), "--no-tools"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(v_stale.returncode, 1)


if __name__ == "__main__":
    unittest.main()
