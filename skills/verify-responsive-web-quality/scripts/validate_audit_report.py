#!/usr/bin/env python3
"""Validate the structure and internal coherence of a web QA audit manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


SCHEMA_VERSION = "1.1"
MODES = {"comprehensive", "focused"}
VERDICTS = {"pass", "pass-with-risks", "fail", "blocked"}
SEVERITIES = {"P0", "P1", "P2"}
CLAIM_TYPES = {"observed", "inferred"}
CONFIDENCE = {"high", "medium", "low"}
STATUSES = {"open", "resolved", "not-reproduced"}
OUTCOMES = {"passed", "failed", "partial", "blocked"}
CATEGORIES = {
    "layout",
    "responsive",
    "interaction",
    "keyboard-focus",
    "accessibility",
    "motion",
    "media",
    "performance",
    "runtime",
    "state",
    "content",
}
COMPREHENSIVE_CATEGORIES = {
    "layout",
    "responsive",
    "interaction",
    "keyboard-focus",
    "accessibility",
    "motion",
    "media",
    "performance",
    "runtime",
    "state",
}
VIEWPORT_CLASSES = {"desktop", "tablet", "mobile"}
MOTION_PREFERENCES = {"no-preference", "reduce", "not-applicable"}
FINDING_ID = re.compile(r"^[A-Z][A-Z0-9-]*-\d{3,}$")
EVIDENCE_ID = re.compile(r"^EVID-\d{3,}$")
COVERAGE_ID = re.compile(r"^COV-\d{3,}$")
SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
CATEGORY_EVIDENCE_TOKENS = {
    "layout": {"screenshot", "layout", "metric", "dom", "trace"},
    "responsive": {"screenshot", "responsive", "layout", "metric", "trace"},
    "interaction": {"interaction", "event", "video", "recording", "trace"},
    "keyboard-focus": {"keyboard", "focus", "video", "recording", "trace"},
    "accessibility": {
        "accessibility",
        "a11y",
        "axe",
        "contrast",
        "screen-reader",
        "dom",
        "focus",
    },
    "motion": {"motion", "animation", "video", "recording", "trace"},
    "media": {"media", "video", "audio", "image", "network", "trace"},
    "performance": {
        "performance",
        "metric",
        "lighthouse",
        "web-vital",
        "profile",
        "trace",
    },
    "runtime": {"runtime", "console", "network", "error", "log", "trace"},
    "state": {"state", "screenshot", "interaction", "trace"},
    "content": {"content", "screenshot", "dom", "text"},
}


def _is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_positive_int(value: Any) -> bool:
    return type(value) is int and value > 0


def _require_string(obj: dict[str, Any], key: str, path: str, errors: list[str]) -> None:
    if not _is_nonempty_string(obj.get(key)):
        errors.append(f"{path}.{key}: expected a non-empty string")


def _require_string_list(
    obj: dict[str, Any], key: str, path: str, errors: list[str], *, allow_empty: bool = False
) -> list[str]:
    value = obj.get(key)
    if not isinstance(value, list):
        errors.append(f"{path}.{key}: expected a list of strings")
        return []
    if not allow_empty and not value:
        errors.append(f"{path}.{key}: expected a non-empty list of strings")
        return []
    if not all(_is_nonempty_string(item) for item in value):
        errors.append(f"{path}.{key}: expected only non-empty strings")
        return []
    if len(value) != len(set(value)):
        errors.append(f"{path}.{key}: duplicate values are not allowed")
    return value


def _valid_timestamp(value: Any) -> bool:
    if not _is_nonempty_string(value):
        return False
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return False
    return parsed.tzinfo is not None


def _validate_target(target: Any, errors: list[str]) -> None:
    if not isinstance(target, dict):
        errors.append("target: expected an object")
        return
    _require_string(target, "name", "target", errors)
    _require_string(target, "scope", "target", errors)
    if not _is_nonempty_string(target.get("url")) and not _is_nonempty_string(target.get("path")):
        errors.append("target: expected a non-empty url or path")
    if not _valid_timestamp(target.get("tested_at")):
        errors.append("target.tested_at: expected an ISO 8601 timestamp with timezone")


def _validate_environment(environment: Any, errors: list[str]) -> bool:
    if not isinstance(environment, dict):
        errors.append("environment: expected an object")
        return False
    browser = environment.get("browser")
    if not isinstance(browser, dict):
        errors.append("environment.browser: expected an object")
    else:
        _require_string(browser, "name", "environment.browser", errors)
        _require_string(browser, "version", "environment.browser", errors)
    for key in ("platform", "auth_state", "test_data"):
        _require_string(environment, key, "environment", errors)
    zoom = environment.get("zoom_percent")
    if type(zoom) is not int or not 25 <= zoom <= 500:
        errors.append("environment.zoom_percent: expected an integer from 25 to 500")

    performance = environment.get("performance")
    if performance is None:
        return False
    if not isinstance(performance, dict):
        errors.append("environment.performance: expected an object")
        return False
    for key in ("method", "network_profile", "cpu_profile"):
        _require_string(performance, key, "environment.performance", errors)
    if not _is_positive_int(performance.get("runs")):
        errors.append("environment.performance.runs: expected a positive integer")
    return True


def _validate_viewports(viewports: Any, mode: Any, errors: list[str]) -> dict[str, str]:
    viewport_map: dict[str, str] = {}
    classes: set[str] = set()
    if not isinstance(viewports, list) or not viewports:
        errors.append("viewports: expected a non-empty list")
        return viewport_map
    for index, viewport in enumerate(viewports):
        path = f"viewports[{index}]"
        if not isinstance(viewport, dict):
            errors.append(f"{path}: expected an object")
            continue
        _require_string(viewport, "id", path, errors)
        _require_string(viewport, "basis", path, errors)
        viewport_id = viewport.get("id")
        if _is_nonempty_string(viewport_id):
            if viewport_id in viewport_map:
                errors.append(f"{path}.id: duplicate id {viewport_id!r}")
        viewport_class = viewport.get("class")
        if viewport_class not in VIEWPORT_CLASSES:
            errors.append(f"{path}.class: expected one of {sorted(VIEWPORT_CLASSES)}")
        else:
            classes.add(viewport_class)
            if _is_nonempty_string(viewport_id):
                viewport_map[viewport_id] = viewport_class
        for key in ("width", "height"):
            if not _is_positive_int(viewport.get(key)):
                errors.append(f"{path}.{key}: expected a positive integer")
        width = viewport.get("width")
        height = viewport.get("height")
        intentional_small = viewport.get("intentional_small_viewport", False)
        if type(intentional_small) is not bool:
            errors.append(f"{path}.intentional_small_viewport: expected a boolean when present")
        if (
            _is_positive_int(width)
            and _is_positive_int(height)
            and (width < 200 or height < 200)
            and intentional_small is not True
        ):
            errors.append(
                f"{path}: dimensions below 200 CSS px require intentional_small_viewport: true and an explicit basis"
            )
    if mode == "comprehensive":
        missing = VIEWPORT_CLASSES - classes
        if missing:
            errors.append(f"viewports: comprehensive mode is missing classes {sorted(missing)}")
    return viewport_map


def _validate_evidence_ref(ref: str, base_dir: Path, path: str, errors: list[str]) -> None:
    parsed = urlparse(ref)
    if parsed.scheme:
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            errors.append(f"{path}: expected an http(s) URL or a relative file path")
        return
    ref_path = Path(ref)
    if ref_path.is_absolute() or ".." in ref_path.parts:
        errors.append(f"{path}: local evidence must be a portable path relative to the manifest")
        return
    if not (base_dir / ref_path).is_file():
        errors.append(f"{path}: relative evidence file does not exist: {ref!r}")


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _evidence_ref_key(item: dict[str, Any]) -> str:
    ref = str(item.get("ref", "")).strip()
    parsed = urlparse(ref)
    if parsed.scheme:
        return parsed._replace(
            scheme=parsed.scheme.lower(), netloc=parsed.netloc.lower(), fragment=""
        ).geturl()
    return Path(ref).as_posix()


def _validate_evidence(evidence: Any, base_dir: Path, errors: list[str]) -> dict[str, dict[str, Any]]:
    evidence_map: dict[str, dict[str, Any]] = {}
    if not isinstance(evidence, list):
        errors.append("evidence: expected a list")
        return evidence_map
    for index, item in enumerate(evidence):
        path = f"evidence[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path}: expected an object")
            continue
        evidence_id = item.get("id")
        if not _is_nonempty_string(evidence_id) or not EVIDENCE_ID.fullmatch(evidence_id):
            errors.append(f"{path}.id: expected an id such as EVID-001")
        elif evidence_id in evidence_map:
            errors.append(f"{path}.id: duplicate id {evidence_id!r}")
        else:
            evidence_map[evidence_id] = item
        _require_string(item, "kind", path, errors)
        _require_string(item, "ref", path, errors)
        ref = item.get("ref")
        if _is_nonempty_string(ref):
            _validate_evidence_ref(ref, base_dir, f"{path}.ref", errors)
        sha256 = item.get("sha256")
        if sha256 is not None:
            if not _is_nonempty_string(sha256) or not SHA256.fullmatch(sha256):
                errors.append(f"{path}.sha256: expected a 64-character hexadecimal digest")
            elif _is_nonempty_string(ref) and not urlparse(ref).scheme:
                evidence_path = base_dir / Path(ref)
                if evidence_path.is_file() and _file_sha256(evidence_path) != sha256.lower():
                    errors.append(f"{path}.sha256: does not match the referenced local file")
        if "note" in item and not _is_nonempty_string(item.get("note")):
            errors.append(f"{path}.note: expected a non-empty string when present")
    return evidence_map


def _validate_coverage(
    coverage: Any,
    mode: Any,
    viewport_map: dict[str, str],
    evidence_map: dict[str, dict[str, Any]],
    errors: list[str],
) -> tuple[Counter[str], dict[str, list[dict[str, Any]]], bool, bool]:
    outcomes: Counter[str] = Counter()
    finding_links: dict[str, list[dict[str, Any]]] = defaultdict(list)
    referenced_viewports: set[str] = set()
    coverage_ids: set[str] = set()
    covered_categories: set[str] = set()
    has_performance_check = False
    has_reduced_motion_check = False
    if not isinstance(coverage, list) or not coverage:
        errors.append("coverage: expected a non-empty list")
        return outcomes, finding_links, has_performance_check, has_reduced_motion_check

    for row_index, row in enumerate(coverage):
        row_path = f"coverage[{row_index}]"
        if not isinstance(row, dict):
            errors.append(f"{row_path}: expected an object")
            continue
        row_id = row.get("id")
        if not _is_nonempty_string(row_id) or not COVERAGE_ID.fullmatch(row_id):
            errors.append(f"{row_path}.id: expected an id such as COV-001")
        elif row_id in coverage_ids:
            errors.append(f"{row_path}.id: duplicate id {row_id!r}")
        else:
            coverage_ids.add(row_id)
        for key in ("route", "role", "state", "interaction"):
            _require_string(row, key, row_path, errors)
        viewport_id = row.get("viewport_id")
        if viewport_id not in viewport_map:
            errors.append(f"{row_path}.viewport_id: unknown viewport id {viewport_id!r}")
        else:
            referenced_viewports.add(viewport_id)
        if row.get("motion_preference") not in MOTION_PREFERENCES:
            errors.append(
                f"{row_path}.motion_preference: expected one of {sorted(MOTION_PREFERENCES)}"
            )

        checks = row.get("checks")
        if not isinstance(checks, list) or not checks:
            errors.append(f"{row_path}.checks: expected a non-empty list")
            continue
        seen_categories: set[str] = set()
        for check_index, check in enumerate(checks):
            check_path = f"{row_path}.checks[{check_index}]"
            if not isinstance(check, dict):
                errors.append(f"{check_path}: expected an object")
                continue
            category = check.get("category")
            if category not in CATEGORIES:
                errors.append(f"{check_path}.category: expected one of {sorted(CATEGORIES)}")
            elif category in seen_categories:
                errors.append(f"{check_path}.category: duplicate category {category!r} in this row")
            else:
                seen_categories.add(category)
                covered_categories.add(category)
            outcome = check.get("outcome")
            if outcome not in OUTCOMES:
                errors.append(f"{check_path}.outcome: expected one of {sorted(OUTCOMES)}")
            else:
                outcomes[outcome] += 1
            evidence_ids = _require_string_list(
                check, "evidence_ids", check_path, errors, allow_empty=True
            )
            finding_ids = _require_string_list(
                check, "finding_ids", check_path, errors, allow_empty=True
            )
            unknown_evidence = [item for item in evidence_ids if item not in evidence_map]
            if unknown_evidence:
                errors.append(f"{check_path}.evidence_ids: unknown ids {unknown_evidence}")
            if category in CATEGORY_EVIDENCE_TOKENS and outcome != "blocked" and evidence_ids:
                allowed_tokens = CATEGORY_EVIDENCE_TOKENS[category]
                evidence_kinds = [
                    str(evidence_map[item].get("kind", "")).lower()
                    for item in evidence_ids
                    if item in evidence_map
                ]
                if not any(
                    token in kind
                    for kind in evidence_kinds
                    for token in allowed_tokens
                ):
                    errors.append(
                        f"{check_path}.evidence_ids: no evidence kind is compatible with category {category!r}"
                    )
            for finding_id in finding_ids:
                finding_links[finding_id].append(
                    {
                        "route": str(row.get("route", "")),
                        "viewport_id": str(viewport_id),
                        "state": str(row.get("state", "")),
                        "category": str(category),
                        "outcome": str(outcome),
                        "evidence_ids": list(evidence_ids),
                    }
                )
            if outcome in {"passed", "failed", "partial"} and not evidence_ids:
                errors.append(f"{check_path}.evidence_ids: required for outcome {outcome!r}")
            if outcome == "failed" and not finding_ids:
                errors.append(f"{check_path}.finding_ids: required for a failed check")
            if outcome == "blocked" and finding_ids:
                errors.append(f"{check_path}.finding_ids: must be empty for outcome 'blocked'")
            if outcome in {"partial", "blocked"} and not _is_nonempty_string(check.get("limitation")):
                errors.append(f"{check_path}.limitation: required for outcome {outcome!r}")
            if category == "performance" and outcome != "blocked":
                has_performance_check = True
            if category == "motion" and row.get("motion_preference") == "reduce":
                has_reduced_motion_check = True

    missing = set(viewport_map) - referenced_viewports
    if missing:
        errors.append(f"coverage: no rows reference viewport ids {sorted(missing)}")
    if mode == "comprehensive":
        missing_categories = COMPREHENSIVE_CATEGORIES - covered_categories
        if missing_categories:
            errors.append(
                "coverage: comprehensive mode is missing check categories "
                f"{sorted(missing_categories)}"
            )
        if not has_reduced_motion_check:
            errors.append(
                "coverage: comprehensive mode requires a motion check with motion_preference 'reduce'"
            )
    return outcomes, finding_links, has_performance_check, has_reduced_motion_check


def _validate_finding_evidence_ids(
    obj: dict[str, Any],
    key: str,
    path: str,
    evidence_map: dict[str, dict[str, Any]],
    errors: list[str],
) -> list[str]:
    evidence_ids = _require_string_list(obj, key, path, errors)
    unknown = [item for item in evidence_ids if item not in evidence_map]
    if unknown:
        errors.append(f"{path}.{key}: unknown evidence ids {unknown}")
    return evidence_ids


def _validate_findings(
    findings: Any,
    viewport_map: dict[str, str],
    evidence_map: dict[str, dict[str, Any]],
    errors: list[str],
) -> tuple[dict[str, int], dict[str, dict[str, Any]]]:
    counts = {"P0": 0, "P1": 0, "P2": 0, "observed": 0, "inferred": 0}
    finding_map: dict[str, dict[str, Any]] = {}
    if not isinstance(findings, list):
        errors.append("findings: expected a list")
        return counts, finding_map
    for index, finding in enumerate(findings):
        path = f"findings[{index}]"
        if not isinstance(finding, dict):
            errors.append(f"{path}: expected an object")
            continue
        for key in ("title", "route", "state", "expected", "actual", "next_action"):
            _require_string(finding, key, path, errors)
        finding_id = finding.get("id")
        if not _is_nonempty_string(finding_id) or not FINDING_ID.fullmatch(finding_id):
            errors.append(f"{path}.id: expected a stable id such as LAYOUT-001")
        elif finding_id in finding_map:
            errors.append(f"{path}.id: duplicate id {finding_id!r}")
        else:
            finding_map[finding_id] = finding

        category = finding.get("category")
        if category not in CATEGORIES:
            errors.append(f"{path}.category: expected one of {sorted(CATEGORIES)}")
        severity = finding.get("severity")
        if severity not in SEVERITIES:
            errors.append(f"{path}.severity: expected one of {sorted(SEVERITIES)}")
        else:
            counts[severity] += 1
        claim_type = finding.get("claim_type")
        if claim_type not in CLAIM_TYPES:
            errors.append(f"{path}.claim_type: expected one of {sorted(CLAIM_TYPES)}")
        else:
            counts[claim_type] += 1
        confidence = finding.get("confidence")
        if confidence not in CONFIDENCE:
            errors.append(f"{path}.confidence: expected one of {sorted(CONFIDENCE)}")
        status = finding.get("status")
        if status not in STATUSES:
            errors.append(f"{path}.status: expected one of {sorted(STATUSES)}")
        reproduced = finding.get("reproduced")
        if type(reproduced) is not bool:
            errors.append(f"{path}.reproduced: expected a boolean")

        _require_string_list(finding, "steps", path, errors)
        finding_viewports = _require_string_list(finding, "viewports", path, errors)
        unknown_viewports = [item for item in finding_viewports if item not in viewport_map]
        if unknown_viewports:
            errors.append(f"{path}.viewports: unknown viewport ids {unknown_viewports}")
        evidence_ids = _validate_finding_evidence_ids(
            finding, "evidence_ids", path, evidence_map, errors
        )

        if claim_type == "observed":
            if status == "open" and reproduced is not True:
                errors.append(f"{path}.reproduced: observed open findings must be reproduced")
            if status in {"resolved", "not-reproduced"} and reproduced is not False:
                errors.append(
                    f"{path}.reproduced: resolved and not-reproduced findings must be false"
                )
        if claim_type == "inferred":
            _require_string(finding, "basis", path, errors)
            if severity == "P0":
                errors.append(f"{path}.severity: inferred findings cannot be P0")
            if status != "open":
                errors.append(f"{path}.status: inferred findings must remain open")
            if reproduced is not False:
                errors.append(f"{path}.reproduced: inferred findings must be false")

        if severity == "P0":
            p0_evidence = [evidence_map[item] for item in evidence_ids if item in evidence_map]
            kinds = {str(item.get("kind")) for item in p0_evidence}
            hashes = [str(item.get("sha256", "")).lower() for item in p0_evidence]
            refs = {_evidence_ref_key(item) for item in p0_evidence}
            if claim_type != "observed" or confidence != "high":
                errors.append(f"{path}: P0 must be observed and high confidence")
            if status not in {"open", "resolved"}:
                errors.append(f"{path}.status: P0 cannot be not-reproduced")
            if status == "open" and reproduced is not True:
                errors.append(f"{path}.reproduced: an open P0 must reproduce")
            if status == "resolved" and reproduced is not False:
                errors.append(f"{path}.reproduced: a resolved P0 must no longer reproduce")
            if len(kinds) < 2:
                errors.append(f"{path}.evidence_ids: P0 requires at least two evidence kinds")
            if len(p0_evidence) < 2 or any(not SHA256.fullmatch(item) for item in hashes):
                errors.append(f"{path}.evidence_ids: P0 evidence requires SHA-256 digests")
            elif len(set(hashes)) < 2:
                errors.append(f"{path}.evidence_ids: P0 evidence must have distinct SHA-256 digests")
            if len(refs) < 2:
                errors.append(f"{path}.evidence_ids: P0 evidence must reference distinct artifacts")

        if status == "resolved":
            if claim_type != "observed" or reproduced is not False:
                errors.append(
                    f"{path}: resolved findings must be observed and must no longer reproduce"
                )
            before_after = finding.get("before_after")
            if not isinstance(before_after, dict):
                errors.append(f"{path}.before_after: required when status is resolved")
            else:
                before_ids = _validate_finding_evidence_ids(
                    before_after, "before_evidence_ids", f"{path}.before_after", evidence_map, errors
                )
                after_ids = _validate_finding_evidence_ids(
                    before_after, "after_evidence_ids", f"{path}.before_after", evidence_map, errors
                )
                if set(before_ids) & set(after_ids):
                    errors.append(f"{path}.before_after: before and after evidence must be distinct")
                before_items = [evidence_map[item] for item in before_ids if item in evidence_map]
                after_items = [evidence_map[item] for item in after_ids if item in evidence_map]
                all_items = before_items + after_items
                hashes = [str(item.get("sha256", "")).lower() for item in all_items]
                if any(not SHA256.fullmatch(item) for item in hashes):
                    errors.append(
                        f"{path}.before_after: before and after evidence require SHA-256 digests"
                    )
                else:
                    before_hashes = {str(item.get("sha256")).lower() for item in before_items}
                    after_hashes = {str(item.get("sha256")).lower() for item in after_items}
                    if before_hashes & after_hashes:
                        errors.append(
                            f"{path}.before_after: before and after evidence must have distinct digests"
                        )
                before_refs = {_evidence_ref_key(item) for item in before_items}
                after_refs = {_evidence_ref_key(item) for item in after_items}
                if before_refs & after_refs:
                    errors.append(
                        f"{path}.before_after: before and after evidence must reference distinct artifacts"
                    )
    return counts, finding_map


def _cross_validate_links(
    finding_links: dict[str, list[dict[str, Any]]],
    finding_map: dict[str, dict[str, Any]],
    errors: list[str],
) -> None:
    for finding_id, links in finding_links.items():
        finding = finding_map.get(finding_id)
        if finding is None:
            errors.append(f"coverage: references unknown finding id {finding_id!r}")
            continue
        for link in links:
            if link["route"] != finding.get("route"):
                errors.append(f"coverage: finding {finding_id!r} is linked from a different route")
            if link["viewport_id"] not in finding.get("viewports", []):
                errors.append(f"coverage: finding {finding_id!r} is linked from an unlisted viewport")
            if link["state"] != finding.get("state"):
                errors.append(f"coverage: finding {finding_id!r} is linked from a different state")
            if link["category"] != finding.get("category"):
                errors.append(f"coverage: finding {finding_id!r} is linked from a different category")
            if not set(link.get("evidence_ids", [])) & set(finding.get("evidence_ids", [])):
                errors.append(
                    f"coverage: check and finding {finding_id!r} must share at least one evidence id"
                )
            if link["outcome"] == "failed" and (
                finding.get("status") != "open"
                or finding.get("claim_type") != "observed"
                or finding.get("reproduced") is not True
            ):
                errors.append(
                    f"coverage: failed checks must link open, observed, reproduced findings, got {finding_id!r}"
                )
            if link["outcome"] == "passed" and finding.get("status") != "resolved":
                errors.append(f"coverage: passed checks may only link resolved findings, got {finding_id!r}")
    unlinked = set(finding_map) - set(finding_links)
    if unlinked:
        errors.append(f"findings: ids are not linked from coverage checks {sorted(unlinked)}")


def _validate_summary(summary: Any, expected: dict[str, int], errors: list[str]) -> None:
    if not isinstance(summary, dict):
        errors.append("summary: expected an object")
        return
    for key, count in expected.items():
        value = summary.get(key)
        if type(value) is not int or value < 0:
            errors.append(f"summary.{key}: expected a non-negative integer")
        elif value != count:
            errors.append(f"summary.{key}: expected {count}, got {value!r}")


def _expected_verdict(
    outcomes: Counter[str], finding_map: dict[str, dict[str, Any]]
) -> str:
    total_checks = sum(outcomes.values())
    if total_checks and outcomes["blocked"] == total_checks:
        return "blocked"
    has_open_critical = any(
        finding.get("status") == "open"
        and finding.get("claim_type") == "observed"
        and finding.get("severity") in {"P0", "P1"}
        for finding in finding_map.values()
    )
    if outcomes["failed"] or has_open_critical:
        return "fail"
    has_open_finding = any(
        finding.get("status") in {"open", "not-reproduced"}
        for finding in finding_map.values()
    )
    if outcomes["partial"] or outcomes["blocked"] or has_open_finding:
        return "pass-with-risks"
    return "pass"


def validate_report(report: Any, *, base_dir: Path | None = None) -> list[str]:
    """Return structural validation errors; an empty list does not certify the audit."""
    errors: list[str] = []
    if not isinstance(report, dict):
        return ["root: expected a JSON object"]
    base_dir = (base_dir or Path.cwd()).resolve()
    if report.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version: expected {SCHEMA_VERSION!r}")
    mode = report.get("mode")
    if mode not in MODES:
        errors.append(f"mode: expected one of {sorted(MODES)}")
    verdict = report.get("verdict")
    if verdict not in VERDICTS:
        errors.append(f"verdict: expected one of {sorted(VERDICTS)}")

    _validate_target(report.get("target"), errors)
    has_performance_context = _validate_environment(report.get("environment"), errors)
    viewport_map = _validate_viewports(report.get("viewports"), mode, errors)
    evidence_map = _validate_evidence(report.get("evidence"), base_dir, errors)
    outcomes, finding_links, has_performance_check, _ = _validate_coverage(
        report.get("coverage"), mode, viewport_map, evidence_map, errors
    )
    counts, finding_map = _validate_findings(
        report.get("findings"), viewport_map, evidence_map, errors
    )
    _cross_validate_links(finding_links, finding_map, errors)
    _validate_summary(report.get("summary"), counts, errors)

    limitations = report.get("limitations")
    if not isinstance(limitations, list) or not all(
        _is_nonempty_string(item) for item in limitations
    ):
        errors.append("limitations: expected a list of non-empty strings")
        limitations = []
    if (outcomes["partial"] or outcomes["blocked"]) and not limitations:
        errors.append("limitations: required when coverage is partial or blocked")
    if has_performance_check and not has_performance_context:
        errors.append("environment.performance: required when a performance check is executed")

    expected_verdict = _expected_verdict(outcomes, finding_map)
    if verdict in VERDICTS and verdict != expected_verdict:
        errors.append(f"verdict: expected {expected_verdict!r} from checks and findings, got {verdict!r}")
    return errors


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate the structure and internal coherence of a responsive web QA manifest."
    )
    parser.add_argument("report", type=Path, help="Path to the audit report JSON file")
    args = parser.parse_args(argv)
    try:
        report = _load_json(args.report)
    except ValueError as exc:
        print(f"STRUCTURALLY INVALID: {exc}", file=sys.stderr)
        return 2
    errors = validate_report(report, base_dir=args.report.parent)
    if errors:
        print(f"STRUCTURALLY INVALID: {len(errors)} validation error(s)", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    finding_count = len(report.get("findings", []))
    coverage_count = len(report.get("coverage", []))
    print(
        "STRUCTURALLY VALID: "
        f"{coverage_count} coverage row(s), {finding_count} finding(s); "
        "this does not certify that the audit occurred or that the product complies"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
