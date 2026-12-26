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


if __name__ == "__main__":
    unittest.main()
