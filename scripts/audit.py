#!/usr/bin/env python3
"""Cross-dataset integrity auditor for papers, evidence_audit, excluded, verification, and agreement data.

    python3 scripts/audit.py
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

try:
    from scripts import common
except ImportError:
    import common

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


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit cross-file dataset integrity.")
    ap.parse_args()
    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    audit = common.load_yaml(common.AUDIT_PATH, default={})
    excluded = common.load_yaml(common.EXCLUDED_PATH, default=[])
    ev_errors, ev_warnings = audit_evidence(papers, audit)
    ex_errors, ex_warnings = audit_excluded(papers, excluded)
    errors = ev_errors + ex_errors
    warnings = ev_warnings + ex_warnings
    for w in warnings:
        print(f"WARN: {w}", file=sys.stderr)
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    print(f"evidence_audit: {len(audit.get('records', []))} records; excluded: {len(excluded)} entries "
          f"({len(errors)} errors, {len(warnings)} warnings)")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
