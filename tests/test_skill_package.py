"""Tests for scripts/validate-skill.py against BLINDCHECK and invalid skill packages."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
_spec = importlib.util.spec_from_file_location("validate_skill", SCRIPTS / "validate-skill.py")
validate_skill = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate_skill)


class TestSkillPackage(unittest.TestCase):
    def test_blindcheck_root_package_is_valid(self) -> None:
        errors = validate_skill.validate_skill_package(ROOT, check_parent_match=True)
        self.assertEqual(errors, [], f"BLINDCHECK skill package validation failed: {errors}")

    def test_rejects_mismatched_dir_and_non_spec_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "wrong-name"
            pkg.mkdir()
            (pkg / "SKILL.md").write_text(
                "---\nname: my-skill\ndescription: Valid desc\nbogus-field: nope\n---\n\n" + ("Body text. " * 30),
                encoding="utf-8",
            )
            errs = validate_skill.validate_skill_package(pkg, check_parent_match=True)
            self.assertTrue(any("does not match parent directory" in e for e in errs))
            self.assertTrue(any("non-spec frontmatter field" in e for e in errs))

    def test_rejects_broken_link_and_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "demo"
            pkg.mkdir()
            (pkg / "SKILL.md").write_text(
                "---\nname: demo\ndescription: Demo skill\n---\n\nSee [missing](references/nope.md).\n" + ("Details. " * 30),
                encoding="utf-8",
            )
            (pkg / "empty.md").write_text("", encoding="utf-8")
            errs = validate_skill.validate_skill_package(pkg, check_parent_match=True)
            self.assertTrue(any("Broken relative link" in e for e in errs))
            self.assertTrue(any("Empty file detected" in e for e in errs))


import io
import py_compile
import runpy
import sys
from contextlib import redirect_stdout
from unittest import mock


class TestSkillPackageCoverage(unittest.TestCase):
    def test_frontmatter_edge_cases(self) -> None:
        # Missing opening delimiter
        _, _, e1 = validate_skill.parse_simple_yaml_frontmatter("no frontmatter")
        self.assertTrue(any("opening" in e for e in e1))

        # Missing closing delimiter
        _, _, e2 = validate_skill.parse_simple_yaml_frontmatter("---\nname: x\n")
        self.assertTrue(any("closing" in e for e in e2))

        # Comments, blank lines, bad indentation, missing colon, nested mapping comment & bad entry
        raw = (
            "---\n"
            "# top comment\n"
            "\n"
            "  stray: indent\n"
            "not_a_kv\n"
            "metadata:\n"
            "  # nested comment\n"
            "  bad_nested\n"
            "  author: 'Eshan'\n"
            'license: "MIT"\n'
            "---\n"
            "Body\n"
        )
        fm, _, errs = validate_skill.parse_simple_yaml_frontmatter(raw)
        self.assertEqual(fm["license"], "MIT")
        self.assertEqual(fm["metadata"]["author"], "Eshan")
        self.assertTrue(any("indentation" in e for e in errs))
        self.assertTrue(any("Invalid frontmatter entry" in e for e in errs))
        self.assertTrue(any("nested mapping" in e for e in errs))

    def test_validate_package_error_branches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            # Missing SKILL.md
            empty_dir = tdir / "empty"
            empty_dir.mkdir()
            self.assertTrue(any("Missing required root SKILL.md" in e for e in validate_skill.validate_skill_package(empty_dir)))

            # Bad name/desc/compat/metadata/short body/invalid json/py syntax error/bad subagent
            pkg = tdir / "badpkg"
            (pkg / "schemas").mkdir(parents=True)
            (pkg / "scripts").mkdir()
            (pkg / "integrations" / "claude-code" / "agents").mkdir(parents=True)
            (pkg / "tests" / "fixtures").mkdir(parents=True)
            (pkg / "__pycache__").mkdir()
            (pkg / "tests" / "fixtures" / "ok_empty.txt").write_text("", encoding="utf-8")
            (pkg / "__pycache__" / "skip.pyc").write_text("", encoding="utf-8")
            (pkg / "schemas" / "bad.json").write_text("{bad", encoding="utf-8")
            (pkg / "scripts" / "bad.py").write_text("def broken(:\n", encoding="utf-8")
            (pkg / "integrations" / "claude-code" / "agents" / "agent.md").write_text(
                "---\nbogus: 1\n---\nNo name or desc\n", encoding="utf-8"
            )
            (pkg / "integrations" / "claude-code" / "agents" / "no_fm.md").write_text(
                "no frontmatter\n", encoding="utf-8"
            )
            (pkg / "SKILL.md").write_text(
                "---\n"
                "name: INVALID_NAME_" + "x" * 60 + "\n"
                "description: " + "d" * 1030 + "\n"
                "compatibility: " + "c" * 510 + "\n"
                "metadata: not-a-mapping\n"
                "---\n"
                "Short body [ext](https://example.com)\n",
                encoding="utf-8",
            )
            errs = validate_skill.validate_skill_package(pkg, check_parent_match=False)
            joined = "\n".join(errs)
            for token in (
                "exceeds 64 characters",
                "lowercase alphanumeric",
                "description",
                "compatibility",
                "metadata",
                "short",
                "Invalid JSON schema",
                "Python syntax error",
                "missing required 'name'",
                "unsupported Claude Code subagent field",
                "Missing opening YAML frontmatter delimiter",
            ):
                self.assertIn(token, joined)

            # Missing name & description, non-str compatibility, non-str metadata value
            pkg2 = tdir / "pkg2"
            pkg2.mkdir()
            (pkg2 / "SKILL.md").write_text(
                "---\nlicense: MIT\n---\n" + ("Body " * 60), encoding="utf-8"
            )
            with mock.patch.object(
                validate_skill,
                "parse_simple_yaml_frontmatter",
                return_value=({"compatibility": 123, "metadata": {"k": 456}}, "x" * 250, []),
            ):
                errs2 = validate_skill.validate_skill_package(pkg2, check_parent_match=False)
                joined2 = "\n".join(errs2)
                for token in ("missing required non-empty 'name'", "missing required non-empty 'description'", "must be a string", "must map string to string"):
                    self.assertIn(token, joined2)

    def test_main_in_process_and_entrypoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad"
            bad.mkdir()
            with redirect_stdout(io.StringIO()):
                self.assertEqual(validate_skill.main([str(bad)]), 1)

        with redirect_stdout(io.StringIO()):
            self.assertEqual(validate_skill.main([str(ROOT), "--no-parent-match"]), 0)

        with (
            mock.patch.object(sys, "argv", [str(SCRIPTS / "validate-skill.py"), str(ROOT), "--no-parent-match"]),
            redirect_stdout(io.StringIO()),
            self.assertRaises(SystemExit) as ctx,
        ):
            runpy.run_path(str(SCRIPTS / "validate-skill.py"), run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
