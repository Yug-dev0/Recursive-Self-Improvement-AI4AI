#!/usr/bin/env python3
"""Compute summary statistics across the RSI -> AI4AI literature database.

    python3 scripts/stats.py
"""
from __future__ import annotations

import argparse
import collections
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


def main() -> None:
    ap = argparse.ArgumentParser(description="Show core taxonomy and coding statistics.")
    ap.parse_args()
    taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    stats = compute_core_stats(taxonomy, papers)
    print(f"Total papers: {stats['total']}")
    print("By part:")
    for item in stats["parts"]:
        print(f"  {item['id']:<14} {item['count']:>4}  {item['title']}")
    print("By scope:", stats["scopes"])
    print("By closure class:", stats["closure_classes"])


if __name__ == "__main__":
    main()
