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


if __name__ == "__main__":
    unittest.main()
