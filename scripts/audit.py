#!/usr/bin/env python3
"""Cross-dataset integrity auditor for papers, evidence_audit, excluded, verification, and agreement data.

    python3 scripts/audit.py
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

try:
    from scripts import agreement, build_readme, common, export_bib
except ImportError:
    import agreement
    import build_readme
    import common
    import export_bib

VALID_EVIDENCE_LEVELS = frozenset({"E0", "E1", "E2", "E3"})
VALID_OUTCOMES = frozenset({"positive", "negative", "inconclusive", "diagnostic only", "none"})


def _normalize_summary_key(item: str) -> str:
    return str(item).split()[0].strip()


def _valid_outcome(value: Any) -> bool:
    text = str(value or "").strip()
    if text in VALID_OUTCOMES:
        return True
    parts = [p.strip() for p in text.split(";") if p.strip()]
    if not parts:
        return False
    return all(any(part == out or part.startswith(out + " ") for out in VALID_OUTCOMES) for part in parts)


def audit_evidence(papers: list[dict[str, Any]], audit: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate `evidence_audit.yaml` keys, levels, outcomes, quotes, and summary parity."""
    errors: list[str] = []
    warnings: list[str] = []
    paper_keys = {p["key"] for p in papers}
    records = audit.get("records", [])
    seen_keys: set[str] = set()
    by_level: dict[str, set[str]] = {lvl: set() for lvl in VALID_EVIDENCE_LEVELS}

    for rec in records:
        key = rec.get("key")
        if not key:
            errors.append("evidence_audit record missing key")
            continue
        if key in seen_keys:
            errors.append(f"evidence_audit duplicate record for {key}")
        seen_keys.add(key)
        if key not in paper_keys:
            errors.append(f"evidence_audit record {key!r} not found in papers.yaml")
        lvl = rec.get("level")
        if lvl not in VALID_EVIDENCE_LEVELS:
            errors.append(f"evidence_audit {key}: invalid level {lvl!r}")
        else:
            by_level[lvl].add(key)
        outcome = rec.get("outcome")
        if not _valid_outcome(outcome):
            errors.append(f"evidence_audit {key}: invalid outcome {outcome!r}")
        reuse = rec.get("evidence_of_reuse_or_fixity") or {}
        comp = rec.get("strongest_comparison") or {}
        if not str(reuse.get("quote", "")).strip() and not str(comp.get("quote", "")).strip():
            warnings.append(f"evidence_audit {key}: missing verbatim quotes")
        if not rec.get("loops"):
            errors.append(f"evidence_audit {key}: missing loops annotation")

    summary = audit.get("audit", {}).get("summary", {})
    for lvl in VALID_EVIDENCE_LEVELS:
        listed = {_normalize_summary_key(x) for x in summary.get(lvl, [])}
        if listed != by_level[lvl]:
            errors.append(f"evidence_audit summary[{lvl}] {sorted(listed)} != records {sorted(by_level[lvl])}")

    return errors, warnings


def audit_excluded(papers: list[dict[str, Any]], excluded: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """Validate `data/excluded.yaml` entries and ensure no key collides with active `papers.yaml`."""
    errors: list[str] = []
    warnings: list[str] = []
    active_keys = {p["key"] for p in papers}
    seen: set[str] = set()
    for item in excluded:
        key = item.get("key")
        if not key:
            errors.append("excluded.yaml entry missing key")
            continue
        if key in seen:
            warnings.append(f"excluded.yaml duplicate key {key!r}")
        seen.add(key)
        if key in active_keys:
            errors.append(f"excluded.yaml key {key!r} still present in papers.yaml")
        if not item.get("title"):
            errors.append(f"excluded.yaml {key}: missing title")
        if not item.get("excluded_reason"):
            errors.append(f"excluded.yaml {key}: missing excluded_reason")
    return errors, warnings


def audit_verification(papers: list[dict[str, Any]], cache: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Check verification cache coverage and flag unverified, mismatch, or stale title records."""
    errors: list[str] = []
    warnings: list[str] = []
    for p in papers:
        key = p["key"]
        rec = cache.get(key)
        if not rec:
            errors.append(f"verification cache missing key {key!r}")
            continue
        status = rec.get("status")
        if status not in ("ok", "manual"):
            errors.append(f"verification status for {key!r} is {status!r} (expected ok or manual)")
        if rec.get("query_title") and rec.get("query_title") != p.get("title"):
            errors.append(f"verification cache query_title stale for {key!r}")
    paper_keys = {p["key"] for p in papers}
    orphans = sorted(set(cache) - paper_keys)
    if orphans:
        warnings.append(f"verification.json retains {len(orphans)} orphaned/historical keys not in papers.yaml")
    return errors, warnings


def audit_taxonomy(taxonomy: list[dict[str, Any]], papers: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """Check taxonomy leaf uniqueness and warn on empty leaf sections."""
    errors: list[str] = []
    warnings: list[str] = []
    leaves: list[str] = []
    for top in taxonomy:
        for child in top.get("children", []):
            leaves.append(child["id"])
    if len(leaves) != len(set(leaves)):
        errors.append("taxonomy.yaml contains duplicate leaf section ids")
    used = {p.get("section") for p in papers}
    empty = [leaf for leaf in leaves if leaf not in used]
    if empty:
        warnings.append(f"empty taxonomy leaves with 0 entries: {', '.join(empty)}")
    return errors, warnings


def run_audit(*, strict: bool = False) -> dict[str, Any]:
    """Run all dataset integrity checks and return a structured report."""
    taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    audit = common.load_yaml(common.AUDIT_PATH, default={})
    excluded = common.load_yaml(common.EXCLUDED_PATH, default=[])
    cache = common.load_json(common.CACHE_PATH, default={})

    readme_errors = build_readme.validate(taxonomy, papers)
    adj_errors = agreement.validate_adjudication()
    bib_text = common.read_text(common.BIB_PATH) if common.BIB_PATH.exists() else ""
    bib_errors = [] if export_bib.has_balanced_braces(bib_text) else ["rsi-ai4ai.bib has unbalanced braces"]

    checks = [
        (readme_errors + adj_errors + bib_errors, []),
        audit_evidence(papers, audit),
        audit_excluded(papers, excluded),
        audit_verification(papers, cache),
        audit_taxonomy(taxonomy, papers),
    ]
    errors = [e for errs, _ in checks for e in errs]
    warnings = [w for _, warns in checks for w in warns]
    if strict:
        errors.extend(f"[strict] {w}" for w in warnings)
    return {
        "papers": len(papers),
        "evidence_records": len(audit.get("records", [])),
        "excluded_entries": len(excluded),
        "verification_entries": len(cache),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit cross-file dataset integrity.")
    ap.add_argument("--strict", action="store_true", help="Treat warnings as non-zero failures")
    ap.add_argument("--json", action="store_true", help="Emit audit results as JSON")
    args = ap.parse_args()
    report = run_audit(strict=args.strict)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for w in report["warnings"]:
            print(f"WARN: {w}", file=sys.stderr)
        for e in report["errors"]:
            print(f"ERROR: {e}", file=sys.stderr)
        print(
            f"audit: {report['papers']} papers, {report['evidence_records']} evidence records, "
            f"{report['excluded_entries']} excluded ({len(report['errors'])} errors, {len(report['warnings'])} warnings)"
        )
    if report["errors"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
