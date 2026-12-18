#!/usr/bin/env python3
"""Search and filter papers in data/papers.yaml from the command line.

    python3 scripts/query.py --scope core-rsi --keyword "Godel"
"""
from __future__ import annotations

import argparse
from typing import Any

try:
    from scripts import common
except ImportError:
    import common


def filter_papers(
    papers: list[dict[str, Any]],
    *,
    keyword: str | None = None,
    section: str | None = None,
    scope: str | None = None,
    locus: str | None = None,
    signal: str | None = None,
    closure: str | None = None,
) -> list[dict[str, Any]]:
    """Filter papers by text keyword and metadata facets."""
    kw = keyword.lower().strip() if keyword else None
    results = []
    for p in papers:
        if section and not (p.get("section", "") == section or p.get("section", "").startswith(section + ".")):
            continue
        if scope and p.get("scope") != scope:
            continue
        if locus and p.get("locus") != locus:
            continue
        if signal and p.get("signal") != signal:
            continue
        if closure and p.get("closure") != closure:
            continue
        if kw:
            haystack = " ".join(
                str(p.get(f, "")) for f in ("key", "short", "title", "authors", "venue", "note")
            ).lower()
            if kw not in haystack:
                continue
        results.append(p)
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description="Search and filter data/papers.yaml.")
    ap.add_argument("-q", "--keyword", help="Case-insensitive substring search in key, title, short, authors, venue, note")
    ap.add_argument("--section", help="Exact section id or top-level prefix (e.g. rsi or ai4ai.kernels)")
    ap.add_argument("--scope", choices=("core-rsi", "core-ai4ai", "support", "background"))
    ap.add_argument("--locus")
    ap.add_argument("--signal")
    ap.add_argument("--closure")
    args = ap.parse_args()

    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    hits = filter_papers(
        papers,
        keyword=args.keyword,
        section=args.section,
        scope=args.scope,
        locus=args.locus,
        signal=args.signal,
        closure=args.closure,
    )
    for p in hits:
        short = f"[{p['short']}] " if p.get("short") else ""
        print(f"{p['key']:<24} {p.get('date', ''):<10} {short}{p['title']}")
    print(f"\nMatched {len(hits)} / {len(papers)} entries")


if __name__ == "__main__":
    main()
