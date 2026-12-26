#!/usr/bin/env python3
"""Export a validated BLINDCHECK assurance-report.json to OASIS SARIF 2.1.0.

Standard-library only. Validates the input report (schema, semantic gates,
and secret-leak check) before exporting. Refuses to emit SARIF from invalid
or unredacted reports.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from redact import redact_text

_VAL_SPEC = importlib.util.spec_from_file_location("validate_report", _SCRIPT_DIR / "validate-report.py")
if _VAL_SPEC is None or _VAL_SPEC.loader is None:
    raise RuntimeError("Could not load sibling validate-report.py")
_validate_report = importlib.util.module_from_spec(_VAL_SPEC)
_VAL_SPEC.loader.exec_module(_validate_report)

SARIF_SCHEMA_URL = "https://json.schemastore.org/sarif-2.1.0.json"

SEVERITY_TO_SARIF_LEVEL = {
    "CRITICAL": "error",
    "HIGH": "error",
    "MEDIUM": "warning",
    "LOW": "note",
    "INFO": "note",
}

SEVERITY_TO_SECURITY_SCORE = {
    "CRITICAL": "9.5",
    "HIGH": "8.0",
    "MEDIUM": "5.5",
    "LOW": "3.0",
    "INFO": "1.0",
}


def _fingerprint(finding: dict[str, Any]) -> str:
    loc = finding.get("location", {})
    raw = "|".join([
        str(finding.get("layer", "")),
        str(finding.get("category", "")),
        str(loc.get("file", "")),
        str(loc.get("start_line", "")),
        str(finding.get("title", "")),
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _normalize_artifact_uri(file_path: str) -> str:
    cleaned = file_path.replace("\\", "/").lstrip("./")
    while cleaned.startswith("/"):
        cleaned = cleaned[1:]
    return cleaned or "unknown"


def convert_report_to_sarif(
    report: dict[str, Any],
    *,
    tool_version: str = "1.0.0",
    validate: bool = True,
) -> dict[str, Any]:
    """Convert an BLINDCHECK assurance report dict to a SARIF 2.1.0 dict."""
    if validate:
        errors = _validate_report.validate_document(report, schema_kind="report", check_secrets=True)
        if errors:
            raise ValueError("Refusing to export invalid BLINDCHECK report:\n- " + "\n- ".join(errors))

    rules_by_id: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []

    for finding in report.get("findings", []):
        if finding.get("status") in {"FALSE_POSITIVE", "FIXED_AND_REVERIFIED"}:
            continue

        layer = str(finding.get("layer", "FUNCTIONAL"))
        category = str(finding.get("category", "general"))
        severity = str(finding.get("severity", "INFO"))
        rule_id = f"BLINDCHECK/{layer}/{category}"

        if rule_id not in rules_by_id:
            rules_by_id[rule_id] = {
                "id": rule_id,
                "name": f"Blindcheck{layer.title()}{''.join(p.title() for p in category.replace('-', '_').split('_'))}",
                "shortDescription": {"text": f"BLINDCHECK {layer} finding ({category})"},
                "defaultConfiguration": {"level": SEVERITY_TO_SARIF_LEVEL.get(severity, "note")},
                "properties": {
                    "tags": ["blindcheck", layer.lower(), category.lower()],
                    "security-severity": SEVERITY_TO_SECURITY_SCORE.get(severity, "1.0"),
                },
            }

        loc = finding.get("location", {})
        start_line = int(loc.get("start_line", 1))
        end_line = int(loc.get("end_line", start_line))
        msg_raw = f"{finding.get('title', '')}: {finding.get('description', '')}".strip()
        msg_text, _ = redact_text(msg_raw)
        rec_text, _ = redact_text(str(finding.get("recommendation", "")))

        result: dict[str, Any] = {
            "ruleId": rule_id,
            "level": SEVERITY_TO_SARIF_LEVEL.get(severity, "note"),
            "message": {"text": msg_text},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": _normalize_artifact_uri(str(loc.get("file", "")))},
                        "region": {
                            "startLine": start_line,
                            "endLine": end_line,
                        },
                    }
                }
            ],
            "partialFingerprints": {
                "blindcheckPrimaryLocationHash/v1": _fingerprint(finding),
            },
            "properties": {
                "blindcheck_id": finding.get("id"),
                "severity": severity,
                "confidence": finding.get("confidence"),
                "status": finding.get("status"),
                "layer": layer,
                "cross_layers": finding.get("cross_layers", []),
                "classification": finding.get("classification"),
                "reproduction_available": bool(finding.get("reproduction", {}).get("available")),
                "recommendation": rec_text,
                "standards_refs": finding.get("standards_refs", []),
            },
        }

        related = finding.get("related_locations") or []
        if related:
            result["relatedLocations"] = [
                {
                    "id": idx + 1,
                    "message": {"text": str(rl.get("role", "Related location"))},
                    "physicalLocation": {
                        "artifactLocation": {"uri": _normalize_artifact_uri(str(rl.get("file", "")))},
                        "region": {
                            "startLine": int(rl.get("start_line", 1)),
                            "endLine": int(rl.get("end_line", rl.get("start_line", 1))),
                        },
                    },
                }
                for idx, rl in enumerate(related)
            ]

        results.append(result)

    project = report.get("project", {})
    sarif_run: dict[str, Any] = {
        "tool": {
            "driver": {
                "name": "BLINDCHECK",
                "version": tool_version,
                "informationUri": "https://agentskills.io/specification",
                "rules": list(rules_by_id.values()),
            }
        },
        "results": results,
        "properties": {
            "report_id": report.get("report_id"),
            "verdict": report.get("verdict"),
            "verdict_rationale": report.get("verdict_rationale"),
            "scope": report.get("scope"),
            "project_name": project.get("name"),
            "revision": project.get("revision"),
        },
    }

    if project.get("revision"):
        sarif_run["versionControlProvenance"] = [
            {
                "repositoryUri": project.get("root_path", ""),
                "revisionId": project.get("revision"),
                "branch": project.get("branch") or "",
            }
        ]

    return {
        "$schema": SARIF_SCHEMA_URL,
        "version": "2.1.0",
        "runs": [sarif_run],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export a validated BLINDCHECK assurance-report.json to SARIF 2.1.0."
    )
    parser.add_argument("report", help="Path to validated BLINDCHECK assurance-report.json.")
    parser.add_argument("--output", "-o", help="Write SARIF JSON to file (stdout if omitted).")
    parser.add_argument("--tool-version", default="1.0.0", help="Tool driver version string.")
    args = parser.parse_args(argv)

    src = Path(args.report)
    if not src.is_file():
        print(f"Error: report file not found: {src}", file=sys.stderr)
        return 2

    try:
        data = json.loads(src.read_text(encoding="utf-8"))
        sarif = convert_report_to_sarif(data, tool_version=args.tool_version, validate=True)
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    payload = json.dumps(sarif, indent=2) + "\n"
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
