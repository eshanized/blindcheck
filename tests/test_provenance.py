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


import io
import os
import runpy
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock


class TestProvenanceCoverage(unittest.TestCase):
    def test_import_guards_and_git_head_errors(self) -> None:
        cleaned = [p for p in sys.path if p != str(SCRIPTS)]
        with mock.patch.object(sys, "path", cleaned):
            spec = importlib.util.spec_from_file_location("provenance_reloaded", SCRIPTS / "provenance.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self.assertIn(str(SCRIPTS), sys.path)

        spec_fail = importlib.util.spec_from_file_location("provenance_fail", SCRIPTS / "provenance.py")
        mod_fail = importlib.util.module_from_spec(spec_fail)
        with mock.patch.object(importlib.util, "spec_from_file_location", return_value=None):
            with self.assertRaises(RuntimeError):
                spec_fail.loader.exec_module(mod_fail)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / ".git").mkdir()
            with mock.patch.object(provenance.subprocess, "run", side_effect=OSError("no git")):
                self.assertIsNone(provenance._git_head(repo))
            with mock.patch.object(
                provenance.subprocess,
                "run",
                return_value=subprocess.CompletedProcess([], 0, stdout="deadbeef\n", stderr=""),
            ):
                self.assertEqual(provenance._git_head(repo), "deadbeef")

            # max_configs break
            (repo / "pyproject.toml").write_text("a\n", encoding="utf-8")
            (repo / "Cargo.toml").write_text("b\n", encoding="utf-8")
            self.assertEqual(len(provenance._collect_configs(repo, max_configs=1)), 1)

    def test_build_and_verify_edge_cases(self) -> None:
        with self.assertRaises(FileNotFoundError):
            provenance.build_provenance(Path("/nonexistent/blindcheck_root"), ["a.py"], include_tools=False)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
            os.symlink(repo / "a.py", repo / "link.py")

            snap = provenance.build_provenance(repo, ["missing.py", "link.py", "a.py"], include_tools=False)
            self.assertTrue(any("missing at snapshot time" in n for n in snap["notes"]))
            self.assertTrue(any("Skipped symlink target" in n for n in snap["notes"]))

            # Escape path inside manifest during verify
            snap_bad = dict(snap)
            snap_bad["file_hashes"] = {"../escape.py": "0" * 64}
            res = provenance.verify_provenance(snap_bad, root=repo, check_tools=False)
            self.assertFalse(res["fresh"])
            self.assertIn("file_escape:../escape.py", res["reasons"])

    def test_main_in_process_branches_and_entrypoint(self) -> None:
        with redirect_stderr(io.StringIO()):
            self.assertEqual(provenance.main(["snapshot", "/nonexistent/root", "a.py", "--no-tools"]), 2)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(provenance.main(["verify", "/nonexistent/manifest.json", "--no-tools"]), 2)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "a.py").write_text("1\n", encoding="utf-8")

            bad_json = Path(tmp) / "bad.json"
            bad_json.write_text("{bad", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(provenance.main(["verify", str(bad_json), "--no-tools"]), 1)

            # snapshot to stdout
            sbuf = io.StringIO()
            with redirect_stdout(sbuf):
                self.assertEqual(provenance.main(["snapshot", str(repo), "a.py", "--no-tools"]), 0)
            self.assertIn("file_hashes", json.loads(sbuf.getvalue()))

            # snapshot to nested output file
            manifest = Path(tmp) / "nested" / "prov.json"
            self.assertEqual(provenance.main(["snapshot", str(repo), "a.py", "--no-tools", "-o", str(manifest)]), 0)

            # verify fresh in-process
            vbuf = io.StringIO()
            with redirect_stdout(vbuf):
                self.assertEqual(provenance.main(["verify", str(manifest), "--no-tools"]), 0)
            self.assertTrue(json.loads(vbuf.getvalue())["fresh"])

            # __main__ guard
            mbuf = io.StringIO()
            with (
                mock.patch.object(sys, "argv", [str(SCRIPTS / "provenance.py"), "verify", str(manifest), "--no-tools"]),
                redirect_stdout(mbuf),
                self.assertRaises(SystemExit) as ctx,
            ):
                runpy.run_path(str(SCRIPTS / "provenance.py"), run_name="__main__")
            self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
