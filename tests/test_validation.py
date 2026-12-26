"""Tests for semantic assurance integrity gates in scripts/validate-report.py."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
_spec = importlib.util.spec_from_file_location("validate_report", SCRIPTS / "validate-report.py")
validate_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate_report)

from tests.test_schemas import _sample_contract, _sample_finding, _sample_report


class TestValidationSemantics(unittest.TestCase):
    def test_confirmed_without_evidence_rejected(self) -> None:
        f = _sample_finding()
        f["evidence"] = []
        errs = validate_report.validate_document(f, "finding")
        self.assertTrue(any("non-empty evidence" in e for e in errs))

    def test_confirmed_without_reproduction_rejected(self) -> None:
        f = _sample_finding()
        f["reproduction"] = {"available": False, "steps": []}
        errs = validate_report.validate_document(f, "finding")
        self.assertTrue(any("reproduction.available=true" in e for e in errs))
        self.assertTrue(any("reproduction.steps" in e for e in errs))

    def test_invalid_line_range_rejected(self) -> None:
        f = _sample_finding()
        f["location"]["start_line"] = 20
        f["location"]["end_line"] = 10
        errs = validate_report.validate_document(f, "finding")
        self.assertTrue(any("start_line" in e for e in errs))

    def test_verified_with_high_confirmed_finding_rejected(self) -> None:
        report = _sample_report([_sample_finding(severity="HIGH", status="CONFIRMED")], verdict="VERIFIED")
        report["layer_results"]["MATHEMATICAL"]["verdict"] = "VERIFIED"
        errs = validate_report.validate_document(report, "report")
        self.assertTrue(any("cannot be VERIFIED" in e for e in errs))

    def test_verified_with_incomplete_layer_rejected(self) -> None:
        report = _sample_report([], verdict="VERIFIED")
        report["layer_results"]["MATHEMATICAL"]["finding_ids"] = []
        report["layer_results"]["MATHEMATICAL"]["verdict"] = "PARTIALLY_VERIFIED"
        errs = validate_report.validate_document(report, "report")
        self.assertTrue(any("non-passing layers" in e for e in errs))

    def test_duplicate_finding_ids_rejected(self) -> None:
        f1 = _sample_finding(fid="BLINDCHECK-0001")
        f2 = _sample_finding(fid="BLINDCHECK-0001")
        report = _sample_report([f1, f2], verdict="FAILED")
        errs = validate_report.validate_document(report, "report")
        self.assertTrue(any("duplicate finding id" in e for e in errs))

    def test_unknown_finding_reference_in_layer_rejected(self) -> None:
        report = _sample_report([], verdict="FAILED")
        errs = validate_report.validate_document(report, "report")
        self.assertTrue(any("unknown finding id" in e for e in errs))

    def test_not_applicable_blank_rationale_rejected(self) -> None:
        report = _sample_report([], verdict="FAILED")
        report["layer_results"]["MATHEMATICAL"]["finding_ids"] = []
        report["layer_results"]["MATHEMATICAL"]["verdict"] = "NOT_APPLICABLE"
        report["layer_results"]["MATHEMATICAL"]["rationale"] = "   "
        errs = validate_report.validate_document(report, "report")
        self.assertTrue(any("minLength" in e or "rationale" in e for e in errs))

    def test_forbidden_confidence_percentage_rejected(self) -> None:
        report = _sample_report([], verdict="FAILED")
        report["layer_results"]["MATHEMATICAL"]["finding_ids"] = []
        report["confidence_percentage"] = 92
        errs = validate_report.validate_document(report, "report")
        self.assertTrue(any("misleading single confidence percentage" in e for e in errs))

    def test_raw_secret_in_report_rejected(self) -> None:
        f = _sample_finding()
        # Construct synthetic AWS-like key dynamically to avoid static literal warnings
        synthetic = "AKIA" + "IOSFODNN7EXAMPLE"
        f["evidence"][0]["result"] = f"leaked {synthetic}"
        errs = validate_report.validate_document(f, "finding")
        self.assertTrue(any("secret_leak" in e for e in errs))

    def test_frozen_contract_without_frozen_at_rejected(self) -> None:
        c = _sample_contract()
        c["frozen_at"] = None
        errs = validate_report.validate_document(c, "contract")
        self.assertTrue(any("frozen_at" in e for e in errs))

    def test_ref_path_traversal_rejected(self) -> None:
        schema = {"$ref": "../SKILL.md"}
        errs = validate_report.validate_against_schema({}, schema, schema, ROOT / "schemas")
        self.assertTrue(any("failed to resolve $ref" in e for e in errs))

    def test_extended_draft_2020_12_keywords(self) -> None:
        s_dir = ROOT / "schemas"
        schema = {
            "type": "object",
            "properties": {
                "url": {"type": "string", "format": "uri"},
                "email": {"type": "string", "format": "email"},
                "step": {"type": "number", "multipleOf": 0.5, "exclusiveMinimum": 0, "exclusiveMaximum": 10},
                "items": {"type": "array", "maxItems": 2},
                "mode": {"oneOf": [{"const": "a"}, {"const": "b"}]},
                "kind": {"type": "string"},
                "detail": {"type": "string"},
            },
            "patternProperties": {"^x_": {"type": "integer"}},
            "additionalProperties": {"type": "string"},
            "if": {"properties": {"kind": {"const": "strict"}}, "required": ["kind"]},
            "then": {"required": ["detail"]},
            "not": {"required": ["forbidden"]},
        }
        good = {"url": "https://example.com", "email": "a@b.co", "step": 2.5, "items": [1], "mode": "a", "kind": "strict", "detail": "ok", "x_count": 3, "extra": "str"}
        self.assertEqual(validate_report.validate_against_schema(good, schema, schema, s_dir), [])

        bad = {"url": "not-a-uri", "email": "nope", "step": 0, "items": [1, 2, 3], "mode": "c", "kind": "strict", "x_count": "bad", "extra": 123, "forbidden": True}
        errs = validate_report.validate_against_schema(bad, schema, schema, s_dir)
        joined = "\n".join(errs)
        for token in ("URI", "email", "exclusiveMinimum", "maxItems", "oneOf", "detail", "not"):
            self.assertIn(token, joined)


import io
import json
import runpy
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock


class TestValidationCoverage(unittest.TestCase):
    def test_types_formats_and_schema_keywords(self) -> None:
        self.assertFalse(validate_report._is_type(1, "unknown_type"))
        self.assertFalse(validate_report._is_valid_datetime("not-a-datetime"))
        self.assertTrue(validate_report._is_valid_datetime("2026-01-01T00:00:00Z"))

        # Resolve sibling file ref with fragment
        s_dir = ROOT / "schemas"
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "defs.json").write_text(json.dumps({"$defs": {"pos": {"type": "integer", "minimum": 1}}}), encoding="utf-8")
            ref_schema, _ = validate_report._resolve_ref("defs.json#/$defs/pos", {}, {}, tdir)
            self.assertEqual(ref_schema["minimum"], 1)

        # allOf, anyOf, oneOf, else branch, maxLength, maximum, exclusiveMaximum, multipleOf, uniqueItems duplicate
        schema = {
            "allOf": [{"type": "object"}],
            "properties": {
                "a": {"anyOf": [{"type": "string"}, {"type": "integer"}]},
                "s": {"type": "string", "maxLength": 2},
                "n": {"type": "number", "maximum": 5, "exclusiveMaximum": 5, "multipleOf": 2},
                "u": {"type": "array", "uniqueItems": True},
                "k": {"type": "string"},
                "fb": {"type": "string"},
            },
            "if": {"properties": {"k": {"const": "x"}}, "required": ["k"]},
            "then": {"required": ["s"]},
            "else": {"required": ["fb"]},
        }
        bad = {"a": [], "s": "abc", "n": 5, "u": [1, 1], "k": "other"}
        errs = validate_report.validate_against_schema(bad, schema, schema, s_dir)
        joined = "\n".join(errs)
        for token in ("anyOf", "maxLength", "exclusiveMaximum", "multipleOf", "duplicate item", "fb"):
            self.assertIn(token, joined)

        # Maximum violation and core scalar/array constraint violations
        errs_max = validate_report.validate_against_schema(10, {"type": "number", "maximum": 5}, {}, s_dir)
        self.assertTrue(any("maximum" in e for e in errs_max))
        core_schema = {
            "type": "object",
            "properties": {
                "e": {"enum": ["a", "b"]},
                "sl": {"type": "string", "minLength": 5},
                "p": {"type": "string", "pattern": "^[0-9]+$"},
                "dt": {"type": "string", "format": "date-time"},
                "mn": {"type": "number", "minimum": 10},
                "mi": {"type": "array", "minItems": 2},
            },
        }
        core_bad = {"e": "z", "sl": "hi", "p": "abc", "dt": "nope", "mn": 1, "mi": [1]}
        core_errs = "\n".join(validate_report.validate_against_schema(core_bad, core_schema, core_schema, s_dir))
        for token in ("not in enum", "minLength", "does not match pattern", "date-time", "minimum", "minItems"):
            self.assertIn(token, core_errs)

        # Related locations invalid line range
        f = _sample_finding()
        f["related_locations"] = [{"file": "src/a.py", "start_line": 10, "end_line": 2, "role": "bad"}]
        self.assertTrue(any("related_locations[0]" in e for e in validate_report._check_finding_semantics(f, "$")))

        # Non-dict finding and layer_result entries skipped cleanly
        rep = _sample_report([], verdict="FAILED")
        rep["findings"] = ["not-a-dict"]
        rep["layer_results"]["EXTRA"] = "not-a-dict"
        errs_nd = validate_report.validate_document(rep, "report")
        self.assertTrue(errs_nd)

    def test_main_in_process_and_entrypoint(self) -> None:
        with redirect_stderr(io.StringIO()):
            self.assertEqual(validate_report.main(["/nonexistent/file.json"]), 2)

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            bad_json = tdir / "bad.json"
            bad_json.write_text("{bad", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(validate_report.main([str(bad_json)]), 1)

            invalid_f = _sample_finding()
            invalid_f["evidence"] = []
            inv_path = tdir / "invalid.json"
            inv_path.write_text(json.dumps(invalid_f), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(validate_report.main([str(inv_path), "--schema", "finding"]), 1)

            valid_f = _sample_finding()
            val_path = tdir / "valid.json"
            val_path.write_text(json.dumps(valid_f), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(validate_report.main([str(val_path), "--schema", "finding"]), 0)

            with (
                mock.patch.object(sys, "argv", [str(SCRIPTS / "validate-report.py"), str(val_path), "--schema", "finding"]),
                redirect_stdout(io.StringIO()),
                self.assertRaises(SystemExit) as ctx,
            ):
                runpy.run_path(str(SCRIPTS / "validate-report.py"), run_name="__main__")
            self.assertEqual(ctx.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
