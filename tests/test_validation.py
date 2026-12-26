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


if __name__ == "__main__":
    unittest.main()
