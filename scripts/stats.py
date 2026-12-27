#!/usr/bin/env python3
"""Compute summary statistics across the RSI -> AI4AI literature database.

    python3 scripts/stats.py
"""
from __future__ import annotations

import argparse
import collections
import json
from typing import Any

try:
    from scripts import common
except ImportError:
    import common


def compute_core_stats(taxonomy: list[dict[str, Any]], papers: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute counts across taxonomy parts, leaf sections, scopes, and coding tags."""
    part_of = common.section_to_part(taxonomy)
    part_titles = {top["id"]: top["title"] for top in taxonomy}
    parts = collections.Counter()
    sections = collections.Counter()
    scopes = collections.Counter()
    loci = collections.Counter()
    signals = collections.Counter()
    recursive = collections.Counter()
    closures = collections.Counter()
    closure_classes = collections.Counter()

    for p in papers:
        sec = p.get("section", "unknown")
        sections[sec] += 1
        parts[part_of.get(sec, "unknown")] += 1
        scopes[p.get("scope", "uncoded")] += 1
        loci[p.get("locus") or "uncoded"] += 1
        signals[p.get("signal") or "uncoded"] += 1
        rec = p.get("recursive")
        rec_key = "yes" if rec is True else ("no" if rec is False else (str(rec) if rec else "uncoded"))
        recursive[rec_key] += 1
        cls = p.get("closure")
        closures[cls or "uncoded"] += 1
        if cls:
            try:
                closure_classes[common.closure_class(cls)] += 1
            except ValueError:
                closure_classes["invalid"] += 1
        else:
            closure_classes["uncoded"] += 1

    return {
        "total": len(papers),
        "parts": [{"id": top["id"], "title": part_titles[top["id"]], "count": parts[top["id"]]} for top in taxonomy],
        "sections": dict(sections.most_common()),
        "scopes": dict(scopes.most_common()),
        "loci": dict(loci.most_common()),
        "signals": dict(signals.most_common()),
        "recursive": dict(recursive.most_common()),
        "closures": dict(closures.most_common()),
        "closure_classes": dict(closure_classes.most_common()),
    }


def compute_temporal_and_source_stats(
    papers: list[dict[str, Any]],
    cache: dict[str, Any],
) -> dict[str, Any]:
    """Compute publication-year histogram, top venues, identifier/code coverage, and verification breakdown."""
    years: collections.Counter[str] = collections.Counter()
    venues: collections.Counter[str] = collections.Counter()
    verification: collections.Counter[str] = collections.Counter()
    with_code = 0
    with_arxiv = 0
    with_doi = 0

    for p in papers:
        year = str(p.get("date", ""))[:4]
        years[year if year.isdigit() else "unknown"] += 1
        venue = str(p.get("venue", "")).strip() or "Unattributed"
        venues[venue] += 1
        if p.get("code"):
            with_code += 1
        if p.get("arxiv"):
            with_arxiv += 1
        if p.get("doi"):
            with_doi += 1
        verification[cache.get(p["key"], {}).get("status", "unverified")] += 1

    total = len(papers) or 1
    return {
        "years": dict(sorted(years.items())),
        "top_venues": [{"venue": v, "count": n} for v, n in venues.most_common(12)],
        "with_code": with_code,
        "code_rate": round(with_code / total, 4),
        "with_arxiv": with_arxiv,
        "with_doi": with_doi,
        "verification": dict(verification.most_common()),
    }


def compute_evidence_stats(audit: dict[str, Any]) -> dict[str, Any]:
    """Summarize evidence-audit levels (E0-E3) and outcomes."""
    records = audit.get("records", [])
    levels = collections.Counter(r.get("level", "unknown") for r in records)
    outcomes = collections.Counter(r.get("outcome", "unknown") for r in records)
    return {
        "audited_systems": len(records),
        "levels": {lvl: levels.get(lvl, 0) for lvl in ("E0", "E1", "E2", "E3")},
        "outcomes": dict(outcomes.most_common()),
    }


def compute_coding_completeness(papers: list[dict[str, Any]]) -> dict[str, Any]:
    """Count entries missing `locus`, `signal`, or `closure` annotations."""
    missing = {field: 0 for field in ("locus", "signal", "closure")}
    for p in papers:
        for field in missing:
            if not p.get(field):
                missing[field] += 1
    fully_coded = sum(1 for p in papers if all(p.get(f) for f in missing))
    total = len(papers) or 1
    return {
        "fully_coded": fully_coded,
        "fully_coded_rate": round(fully_coded / total, 4),
        "missing": missing,
    }


def collect_all_stats(
    taxonomy: list[dict[str, Any]],
    papers: list[dict[str, Any]],
    cache: dict[str, Any],
    audit: dict[str, Any],
) -> dict[str, Any]:
    """Collect core, temporal/source, coding completeness, and evidence-audit statistics."""
    core = compute_core_stats(taxonomy, papers)
    temporal = compute_temporal_and_source_stats(papers, cache)
    evidence = compute_evidence_stats(audit)
    completeness = compute_coding_completeness(papers)
    return {**core, **temporal, "completeness": completeness, "evidence": evidence}


def render_markdown(stats: dict[str, Any]) -> str:
    """Format dataset statistics as Markdown summary tables."""
    lines = [
        "### Dataset Summary",
        "",
        f"- **Total papers:** {stats['total']}",
        f"- **With open code:** {stats['with_code']} ({stats['code_rate'] * 100:.1f}%)",
        f"- **arXiv / DOI:** {stats['with_arxiv']} arXiv, {stats['with_doi']} DOI",
        f"- **Evidence audit records:** {stats['evidence']['audited_systems']}",
        "",
        "| Part | Entries |",
        "| --- | ---: |",
    ]
    for item in stats["parts"]:
        lines.append(f"| {item['title']} | {item['count']} |")
    lines.extend(["", "| Scope | Entries |", "| --- | ---: |"])
    for scope, count in stats["scopes"].items():
        lines.append(f"| `{scope}` | {count} |")
    lines.extend(["", "| Closure class | Entries |", "| --- | ---: |"])
    for cls, count in stats["closure_classes"].items():
        lines.append(f"| `{cls}` | {count} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Show core taxonomy, coding, and audit statistics.")
    ap.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    args = ap.parse_args()
    taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    cache = common.load_json(common.CACHE_PATH, default={})
    audit = common.load_yaml(common.AUDIT_PATH, default={})
    all_stats = collect_all_stats(taxonomy, papers, cache, audit)

    if args.format == "json":
        print(json.dumps(all_stats, indent=2, ensure_ascii=False))
        return
    if args.format == "markdown":
        print(render_markdown(all_stats), end="")
        return

    print(f"Total papers: {all_stats['total']}")
    print("By part:")
    for item in all_stats["parts"]:
        print(f"  {item['id']:<14} {item['count']:>4}  {item['title']}")
    print("By scope:", all_stats["scopes"])
    print("By closure class:", all_stats["closure_classes"])
    print(f"Code links: {all_stats['with_code']} ({all_stats['code_rate'] * 100:.1f}%)")
    print(f"Identifiers: arXiv={all_stats['with_arxiv']}, DOI={all_stats['with_doi']}")
    print("Verification:", all_stats["verification"])
    print("Evidence levels:", all_stats["evidence"]["levels"])


if __name__ == "__main__":
    main()
