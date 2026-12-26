"""Tests that BLINDCHECK JSON schemas represent realistic multi-layer defects accurately."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
_spec = importlib.util.spec_from_file_location("validate_report", SCRIPTS / "validate-report.py")
validate_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate_report)


def _sample_finding(
    fid: str = "BLINDCHECK-0001",
    layer: str = "MATHEMATICAL",
    severity: str = "HIGH",
    status: str = "CONFIRMED",
    file: str = "src/billing.py",
) -> dict:
    return {
        "id": fid,
        "title": "Invoice split rounding drops remainder cents",
        "severity": severity,
        "confidence": "HIGH",
        "layer": layer,
        "category": "precision_rounding",
        "status": status,
        "classification": "confirmed_defect" if status == "CONFIRMED" else "probable_defect",
        "location": {"file": file, "start_line": 4, "end_line": 7, "symbol": "split_invoice_total"},
        "description": "Naive float rounding causes sum(shares) != total for 10.0 / 3.",
        "impact": "Financial totals fail conservation invariant.",
        "trigger_conditions": ["total=10.0, ways=3"],
        "evidence": [
            {
                "type": "differential_test",
                "description": "Compare split_invoice_total(10.0, 3) against Decimal conservation invariant",
                "result": "sum([3.33, 3.33, 3.33]) == 9.99 != 10.00",
                "command": "python3 -c '...'",
                "artifact": None,
            }
        ],
        "reproduction": {
            "available": status == "CONFIRMED",
            "steps": ["Call split_invoice_total(10.0, 3)", "Sum the returned list"] if status == "CONFIRMED" else [],
            "expected": "10.00",
            "actual": "9.99",
        },
        "recommendation": "Use exact integer cents or Decimal with explicit remainder distribution.",
        "limitations": [],
    }


def _sample_tool_run() -> dict:
    return {
        "tool_name": "python3",
        "version": "Python 3.14.10",
        "command": "python3 -m unittest discover -s tests",
        "timestamp": "2026-12-26T04:00:00Z",
        "exit_status": 0,
        "output_excerpt": "Ran 12 tests in 0.05s - OK",
        "redacted": True,
        "environment_limitations": [],
        "files_examined": ["src/billing.py"],
        "completed": True,
        "duration_ms": 50,
        "timed_out": False,
    }


def _sample_contract() -> dict:
    return {
        "schema_version": "1.0.0",
        "contract_id": "CONTRACT-BILLING-001",
        "created_at": "2026-12-26T03:50:00Z",
        "frozen_at": "2026-12-26T03:55:00Z",
        "frozen_before_inspection": True,
        "scope": {
            "target": "tests/fixtures/python-project",
            "mode": "repository",
            "revision": None,
            "focus_layers": ["MATHEMATICAL", "FUNCTIONAL", "SECURITY", "RELIABILITY", "ARCHITECTURAL"],
        },
        "authoritative_sources": [
            {"source_type": "domain_constraint", "reference": "Currency conservation law", "authority": "provisional"}
        ],
        "requirements": [
            {
                "id": "REQ-001",
                "statement": "Split invoice shares must sum exactly to the input total.",
                "origin": "inferred_provisional",
                "layer": "MATHEMATICAL",
                "preconditions": ["ways >= 1"],
                "postconditions": ["sum(result) == total"],
                "error_conditions": ["ways <= 0 raises ValueError"],
                "acceptance_criteria": ["Conservation holds for 10.00 / 3"],
            }
        ],
        "properties": [
            {
                "id": "PROP-001",
                "layer": "MATHEMATICAL",
                "kind": "invariant",
                "statement": "sum(split(total, n)) == total",
                "verification_method": "differential_test",
                "oracle_source": "Exact integer cents",
            }
        ],
        "verification_plan": [
            {
                "id": "PLAN-001",
                "layer": "MATHEMATICAL",
                "technique": "differential_test",
                "objective": "Verify rounding conservation on non-divisible amounts",
                "evidence_required": "Failing counterexample or passing property run",
                "derived_independently": True,
            }
        ],
        "ambiguities": [
            {
                "id": "AMB-001",
                "description": "Remainder-cent allocation order is undocumented.",
                "impact": "Affects which recipient receives extra cent.",
                "assumption_if_proceeding": "Check conservation invariant regardless of recipient order.",
            }
        ],
    }


def _sample_report(findings: list[dict], verdict: str = "FAILED") -> dict:
    return {
        "schema_version": "1.0.0",
        "report_id": "REPORT-001",
        "generated_at": "2026-12-26T04:05:00Z",
        "project": {
            "name": "billing-demo",
            "root_path": "/example/billing-demo",
            "vcs": None,
            "revision": None,
            "branch": None,
            "dirty": None,
        },
        "scope": {
            "mode": "repository",
            "targets": ["."],
            "audit_depth": "standard",
            "read_only": True,
            "independent_plan_frozen": True,
            "subagent_isolation_used": False,
            "contract_id": "CONTRACT-BILLING-001",
        },
        "discovery_summary": {
            "complete": True,
            "confidence": "HIGH",
            "languages": ["Python"],
            "technologies": ["FastAPI"],
            "file_inventory_summary": {
                "first_party_files": 3,
                "excluded_files": 0,
                "unknown_files": 0,
                "subproject_count": 1,
            },
            "excluded_files": [],
            "risk_distribution": {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 1, "LOW": 1, "INFO": 0},
        },
        "summaries": {
            "executive": "Confirmed rounding conservation defect and SQL injection.",
            "engineering": "Two defects confirmed in billing.py.",
            "mathematical": "Conservation violated for 10.0 / 3.",
            "functional": "Even split works; odd splits fail.",
            "security": "Unsanitized SQL interpolation confirmed.",
            "reliability": "No concurrency primitives used.",
            "architectural": "DB query mixed into billing calculation module.",
        },
        "layer_results": {
            "MATHEMATICAL": {"verdict": "FAILED", "rationale": "BLINDCHECK-0001 confirmed.", "checks_performed": ["differential"], "gaps": [], "finding_ids": ["BLINDCHECK-0001"]},
            "FUNCTIONAL": {"verdict": "VERIFIED", "rationale": "Even splits match.", "checks_performed": ["unit"], "gaps": []},
            "SECURITY": {"verdict": "NOT_APPLICABLE", "rationale": "SQL check deferred in unit sample.", "checks_performed": [], "gaps": []},
            "RELIABILITY": {"verdict": "NOT_APPLICABLE", "rationale": "Single-threaded demo function.", "checks_performed": [], "gaps": []},
            "ARCHITECTURAL": {"verdict": "VERIFIED", "rationale": "Module boundaries traced.", "checks_performed": ["inspection"], "gaps": []},
        },
        "findings": findings,
        "tool_executions": [_sample_tool_run()],
        "unresolved_requirements": ["AMB-001: remainder recipient order"],
        "verification_gaps": [],
        "limitations": ["Sequential fallback used (no subagent isolation)."],
        "verdict": verdict,
        "verdict_rationale": "Confirmed Layer 1 defect BLINDCHECK-0001 violates conservation invariant.",
        "next_actions": ["Fix split_invoice_total with exact Decimal arithmetic."],
    }


class TestSchemas(unittest.TestCase):
    def test_valid_finding_all_five_layers(self) -> None:
        for idx, layer in enumerate(["MATHEMATICAL", "FUNCTIONAL", "SECURITY", "RELIABILITY", "ARCHITECTURAL"], start=1):
            f = _sample_finding(fid=f"BLINDCHECK-000{idx}", layer=layer)
            self.assertEqual(validate_report.validate_document(f, "finding"), [])

    def test_valid_tool_execution(self) -> None:
        self.assertEqual(validate_report.validate_document(_sample_tool_run(), "tool-execution"), [])

    def test_valid_verification_contract(self) -> None:
        self.assertEqual(validate_report.validate_document(_sample_contract(), "contract"), [])

    def test_valid_assurance_report(self) -> None:
        report = _sample_report([_sample_finding()], verdict="FAILED")
        self.assertEqual(validate_report.validate_document(report, "report"), [])


if __name__ == "__main__":
    unittest.main()
