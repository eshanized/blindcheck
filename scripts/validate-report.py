#!/usr/bin/env python3
"""Schema and semantic validator for BLINDCHECK JSON artifacts.

Standard-library only. Implements the Draft 2020-12 JSON Schema subset used
by BLINDCHECK's schemas plus semantic assurance invariants (evidence requirements,
verdict integrity, duplicate IDs, line ranges, and secret-leak detection).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from redact import find_secrets

SCHEMA_FILES = {
    "report": "assurance-report.schema.json",
    "finding": "finding.schema.json",
    "contract": "verification-contract.schema.json",
    "inventory": "project-inventory.schema.json",
    "tool-execution": "tool-execution.schema.json",
    "provenance": "evidence-provenance.schema.json",
}

DEFAULT_SCHEMA_DIR = _SCRIPT_DIR.parent / "schemas"
FORBIDDEN_SCORE_KEYS = {"confidence_percentage", "assurance_score", "confidence_score", "overall_score_pct"}


def _is_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _is_valid_datetime(value: str) -> bool:
    try:
        candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
        parsed = dt.datetime.fromisoformat(candidate)
        return parsed.tzinfo is not None
    except ValueError:
        return False


def _is_valid_uri(value: str) -> bool:
    return bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://\S+$", value))


def _is_valid_email(value: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value))


def _resolve_ref(
    ref: str,
    current_schema: dict[str, Any],
    root_schema: dict[str, Any],
    schema_dir: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Resolve local #/$defs/... or sibling file refs."""
    if ref.startswith("#/"):
        node: Any = root_schema
        for part in ref[2:].split("/"):
            node = node[part]
        return node, root_schema

    file_part, _, frag = ref.partition("#")
    target_path = (schema_dir / file_part).resolve()
    # Prevent path traversal outside schema_dir
    target_path.relative_to(schema_dir.resolve())
    loaded = json.loads(target_path.read_text(encoding="utf-8"))
    if frag:
        node = loaded
        for part in frag.lstrip("/").split("/"):
            node = node[part]
        return node, loaded
    return loaded, loaded


def validate_against_schema(
    value: Any,
    schema: dict[str, Any],
    root_schema: dict[str, Any],
    schema_dir: Path,
    path: str = "$",
) -> list[str]:
    """Validate value against the JSON Schema subset used by BLINDCHECK."""
    errors: list[str] = []

    if "$ref" in schema:
        try:
            ref_schema, ref_root = _resolve_ref(schema["$ref"], schema, root_schema, schema_dir)
        except (KeyError, OSError, ValueError, json.JSONDecodeError) as exc:
            return [f"{path}: failed to resolve $ref '{schema['$ref']}': {exc}"]
        errors.extend(validate_against_schema(value, ref_schema, ref_root, schema_dir, path))
        return errors

    # Boolean / combinator keywords (Draft 2020-12)
    if "allOf" in schema:
        for idx, sub in enumerate(schema["allOf"]):
            errors.extend(validate_against_schema(value, sub, root_schema, schema_dir, f"{path}.allOf[{idx}]"))

    if "anyOf" in schema and not any(
        not validate_against_schema(value, sub, root_schema, schema_dir, path)
        for sub in schema["anyOf"]
    ):
        errors.append(f"{path}: value did not match any schema in anyOf")

    if "oneOf" in schema:
        matches = sum(
            1
            for sub in schema["oneOf"]
            if not validate_against_schema(value, sub, root_schema, schema_dir, path)
        )
        if matches != 1:
            errors.append(f"{path}: value matched {matches} schemas in oneOf (expected exactly 1)")

    if "not" in schema and not validate_against_schema(value, schema["not"], root_schema, schema_dir, path):
        errors.append(f"{path}: value must not match schema in 'not'")

    if "if" in schema:
        cond_ok = not validate_against_schema(value, schema["if"], root_schema, schema_dir, path)
        branch = schema.get("then") if cond_ok else schema.get("else")
        if isinstance(branch, dict):
            errors.extend(validate_against_schema(value, branch, root_schema, schema_dir, path))

    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(value, t) for t in types):
            errors.append(f"{path}: expected type {types}, got {type(value).__name__}")
            return errors

    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}, got {value!r}")

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value {value!r} not in enum {schema['enum']}")

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: string length {len(value)} < minLength {schema['minLength']}")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: string length {len(value)} > maxLength {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: string {value!r} does not match pattern {schema['pattern']!r}")
        fmt = schema.get("format")
        if fmt == "date-time" and not _is_valid_datetime(value):
            errors.append(f"{path}: invalid RFC3339/ISO-8601 date-time with timezone: {value!r}")
        elif fmt == "uri" and not _is_valid_uri(value):
            errors.append(f"{path}: invalid URI format: {value!r}")
        elif fmt == "email" and not _is_valid_email(value):
            errors.append(f"{path}: invalid email format: {value!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: value {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: value {value} > maximum {schema['maximum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errors.append(f"{path}: value {value} <= exclusiveMinimum {schema['exclusiveMinimum']}")
        if "exclusiveMaximum" in schema and value >= schema["exclusiveMaximum"]:
            errors.append(f"{path}: value {value} >= exclusiveMaximum {schema['exclusiveMaximum']}")
        if "multipleOf" in schema and schema["multipleOf"] > 0:
            rem = abs(value / schema["multipleOf"] - round(value / schema["multipleOf"]))
            if rem > 1e-9:
                errors.append(f"{path}: value {value} is not a multipleOf {schema['multipleOf']}")

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{path}: array length {len(value)} < minItems {schema['minItems']}")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: array length {len(value)} > maxItems {schema['maxItems']}")
        if schema.get("uniqueItems"):
            seen: list[str] = []
            for item in value:
                key = json.dumps(item, sort_keys=True)
                if key in seen:
                    errors.append(f"{path}: array contains duplicate item {item!r}")
                    break
                seen.append(key)
        if "items" in schema:
            for idx, item in enumerate(value):
                errors.extend(validate_against_schema(item, schema["items"], root_schema, schema_dir, f"{path}[{idx}]"))

    if isinstance(value, dict):
        props = schema.get("properties", {})
        pat_props = schema.get("patternProperties", {})
        add_props = schema.get("additionalProperties", True)
        for req in schema.get("required", []):
            if req not in value:
                errors.append(f"{path}: missing required property '{req}'")
        for k, v in value.items():
            matched_known = False
            if k in props:
                matched_known = True
                errors.extend(validate_against_schema(v, props[k], root_schema, schema_dir, f"{path}.{k}"))
            for pat, sub in pat_props.items():
                if re.search(pat, k):
                    matched_known = True
                    errors.extend(validate_against_schema(v, sub, root_schema, schema_dir, f"{path}.{k}"))
            if not matched_known:
                if add_props is False:
                    errors.append(f"{path}: unexpected additional property '{k}'")
                elif isinstance(add_props, dict):
                    errors.extend(validate_against_schema(v, add_props, root_schema, schema_dir, f"{path}.{k}"))

    return errors


def _check_finding_semantics(finding: dict[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    loc = finding.get("location", {})
    start = loc.get("start_line")
    end = loc.get("end_line")
    if isinstance(start, int) and isinstance(end, int) and start > end:
        errors.append(f"{prefix}.location: start_line ({start}) > end_line ({end})")

    for idx, rloc in enumerate(finding.get("related_locations", [])):
        rs, re_ = rloc.get("start_line"), rloc.get("end_line")
        if isinstance(rs, int) and isinstance(re_, int) and rs > re_:
            errors.append(f"{prefix}.related_locations[{idx}]: start_line ({rs}) > end_line ({re_})")

    if finding.get("status") == "CONFIRMED":
        if not finding.get("evidence"):
            errors.append(f"{prefix}: CONFIRMED finding must include non-empty evidence")
        repro = finding.get("reproduction", {})
        if not repro.get("available"):
            errors.append(f"{prefix}: CONFIRMED finding must have reproduction.available=true (otherwise downgrade status)")
        if not repro.get("steps"):
            errors.append(f"{prefix}: CONFIRMED finding must include non-empty reproduction.steps")

    return errors


def _check_forbidden_keys(obj: Any, path: str = "$") -> list[str]:
    errors: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_SCORE_KEYS:
                errors.append(f"{path}.{k}: misleading single confidence percentage field is prohibited")
            errors.extend(_check_forbidden_keys(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            errors.extend(_check_forbidden_keys(item, f"{path}[{idx}]"))
    return errors


def validate_document(
    data: Any,
    schema_kind: str,
    schema_dir: Path = DEFAULT_SCHEMA_DIR,
    check_secrets: bool = True,
) -> list[str]:
    schema_path = schema_dir / SCHEMA_FILES[schema_kind]
    root_schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = validate_against_schema(data, root_schema, root_schema, schema_dir)
    errors.extend(_check_forbidden_keys(data))

    if check_secrets:
        raw_text = json.dumps(data)
        secret_hits = find_secrets(raw_text)
        for hit in secret_hits:
            errors.append(f"secret_leak: detected unredacted secret pattern '{hit['rule']}' (len={hit['length']})")

    if schema_kind == "finding" and isinstance(data, dict):
        errors.extend(_check_finding_semantics(data, "$"))

    if schema_kind == "report" and isinstance(data, dict):
        findings = data.get("findings", [])
        seen_ids: set[str] = set()
        blocker_findings: list[str] = []
        for idx, f in enumerate(findings):
            if not isinstance(f, dict):
                continue
            fid = f.get("id")
            if isinstance(fid, str):
                if fid in seen_ids:
                    errors.append(f"$.findings[{idx}]: duplicate finding id '{fid}'")
                seen_ids.add(fid)
            errors.extend(_check_finding_semantics(f, f"$.findings[{idx}]"))
            if f.get("severity") in {"CRITICAL", "HIGH", "MEDIUM"} and f.get("status") in {"CONFIRMED", "PROBABLE"}:
                blocker_findings.append(f"{fid} ({f.get('severity')}/{f.get('status')})")

        layer_results = data.get("layer_results", {})
        incomplete_layers: list[str] = []
        for layer_name, lr in layer_results.items():
            if not isinstance(lr, dict):
                continue
            verdict = lr.get("verdict")
            if verdict == "NOT_APPLICABLE" and not str(lr.get("rationale", "")).strip():
                errors.append(f"$.layer_results.{layer_name}: NOT_APPLICABLE requires non-empty rationale")
            if verdict in {"FAILED", "BLOCKED", "PARTIALLY_VERIFIED"}:
                incomplete_layers.append(f"{layer_name}={verdict}")
            for ref_id in lr.get("finding_ids", []):
                if ref_id not in seen_ids:
                    errors.append(f"$.layer_results.{layer_name}: references unknown finding id '{ref_id}'")

        if data.get("verdict") == "VERIFIED":
            if blocker_findings:
                errors.append(f"$.verdict: cannot be VERIFIED with unresolved material findings: {', '.join(blocker_findings)}")
            if incomplete_layers:
                errors.append(f"$.verdict: cannot be VERIFIED with non-passing layers: {', '.join(incomplete_layers)}")

    if schema_kind == "contract" and isinstance(data, dict) and data.get("frozen_before_inspection") and not data.get("frozen_at"):
        errors.append("$.frozen_at: required when frozen_before_inspection=true")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate BLINDCHECK JSON artifacts against schemas and semantic integrity rules."
    )
    parser.add_argument("file", help="Path to JSON artifact.")
    parser.add_argument(
        "--schema",
        choices=sorted(SCHEMA_FILES),
        default="report",
        help="Schema kind to validate against (default: report).",
    )
    parser.add_argument("--schema-dir", default=str(DEFAULT_SCHEMA_DIR), help="Directory containing JSON schemas.")
    parser.add_argument("--no-secret-check", action="store_true", help="Skip unredacted secret pattern check.")
    args = parser.parse_args(argv)

    target = Path(args.file)
    if not target.is_file():
        print(f"Error: file not found: {target}", file=sys.stderr)
        return 2

    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON: {exc}", file=sys.stderr)
        return 1

    errors = validate_document(
        data,
        schema_kind=args.schema,
        schema_dir=Path(args.schema_dir),
        check_secrets=not args.no_secret_check,
    )
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} issue(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"VALIDATION PASSED: {target} conforms to {args.schema} schema and semantic rules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
