"""Tests for scripts/probe-tools.py."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import importlib.util

_spec = importlib.util.spec_from_file_location("probe_tools", SCRIPTS / "probe-tools.py")
probe_tools = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probe_tools)


class TestProbeTools(unittest.TestCase):
    def test_probe_finds_python3_and_filters_ecosystem(self) -> None:
        res = probe_tools.probe_tools(ecosystem_filter={"Python"})
        self.assertTrue(res["read_only"])
        avail_names = {t["name"] for t in res["available"]}
        self.assertIn("python3", avail_names)
        self.assertEqual(res["installed_count"], len(res["available"]))
        self.assertEqual(res["missing_count"], len(res["missing"]))
        # Rust-specific tools should not appear when filtered solely to Python
        all_names = avail_names | {t["name"] for t in res["missing"]}
        self.assertNotIn("cargo-mutants", all_names)

    def test_cli_json_and_timeout_validation(self) -> None:
        ok = subprocess.run(
            [sys.executable, str(SCRIPTS / "probe-tools.py"), "--ecosystem", "Python"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        data = json.loads(ok.stdout)
        self.assertIn("available", data)

        bad = subprocess.run(
            [sys.executable, str(SCRIPTS / "probe-tools.py"), "--timeout", "0"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(bad.returncode, 2)


import io
import runpy
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock


class TestProbeToolsCoverage(unittest.TestCase):
    def test_sys_path_insert_when_missing(self) -> None:
        cleaned = [p for p in sys.path if p != str(SCRIPTS)]
        with mock.patch.object(sys, "path", cleaned):
            spec = importlib.util.spec_from_file_location("probe_tools_reloaded", SCRIPTS / "probe-tools.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self.assertIn(str(SCRIPTS), sys.path)

    def test_probe_handles_nonzero_timeout_and_oserror(self) -> None:
        with (
            mock.patch.object(probe_tools.shutil, "which", return_value="/usr/bin/fake"),
            mock.patch.object(probe_tools, "TOOL_CATALOG", [("t_fail", "fake", ["--version"], "cat", ["Python"])]),
            mock.patch.object(
                probe_tools.subprocess,
                "run",
                side_effect=[
                    subprocess.CompletedProcess(["/usr/bin/fake", "--version"], 1, stdout="", stderr=""),
                    subprocess.TimeoutExpired(["/usr/bin/fake", "--version"], 0.1),
                    OSError("boom"),
                ],
            ),
        ):
            r1 = probe_tools.probe_tools(ecosystem_filter={"Python"}, timeout=0.1)
            self.assertIn("exited with status 1", r1["available"][0]["note"])
            r2 = probe_tools.probe_tools(ecosystem_filter={"Python"}, timeout=0.1)
            self.assertIn("timed out", r2["available"][0]["note"])
            r3 = probe_tools.probe_tools(ecosystem_filter={"Python"}, timeout=0.1)
            self.assertIn("boom", r3["available"][0]["note"])

    def test_main_in_process_and_output_file(self) -> None:
        out_buf = io.StringIO()
        with redirect_stdout(out_buf):
            rc = probe_tools.main(["--ecosystem", "Python"])
        self.assertEqual(rc, 0)
        self.assertIn("available", json.loads(out_buf.getvalue()))

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            self.assertEqual(probe_tools.main(["--timeout", "0"]), 2)
        self.assertIn("--timeout", err_buf.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "sub" / "tools.json"
            self.assertEqual(probe_tools.main(["--ecosystem", "Python", "--output", str(out_file)]), 0)
            self.assertIn("available", json.loads(out_file.read_text(encoding="utf-8")))

        out_main = io.StringIO()
        with (
            mock.patch.object(sys, "argv", [str(SCRIPTS / "probe-tools.py"), "--ecosystem", "Python"]),
            redirect_stdout(out_main),
            self.assertRaises(SystemExit) as ctx,
        ):
            runpy.run_path(str(SCRIPTS / "probe-tools.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
