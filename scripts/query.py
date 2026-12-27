#!/usr/bin/env python3
"""Search and filter papers in data/papers.yaml from the command line.

    python3 scripts/query.py --scope core-rsi --keyword "Godel"
"""
from __future__ import annotations

import argparse
import json
from typing import Any

try:
    from scripts import build_readme, common, export_bib
except ImportError:
    import build_readme
    import common
    import export_bib


def _paper_year(p: dict[str, Any]) -> int | None:
    y = str(p.get("date", ""))[:4]
    return int(y) if y.isdigit() else None


def filter_papers(
    papers: list[dict[str, Any]],
    *,
    keyword: str | None = None,
    section: str | None = None,
    scope: str | None = None,
    locus: str | None = None,
    signal: str | None = None,
    closure: str | None = None,
    recursive: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    has_code: bool = False,
    uncoded: bool = False,
    provenance: str | None = None,
    keys: set[str] | None = None,
    audit_levels: dict[str, str] | None = None,
    audit_level: str | None = None,
) -> list[dict[str, Any]]:
    """Filter papers by text keyword, temporal range, coding tags, and evidence audit level."""
    kw = keyword.lower().strip() if keyword else None
    results = []
    for p in papers:
        if keys and p.get("key") not in keys:
            continue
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
        if provenance and p.get("provenance", "primary") != provenance:
            continue
        if uncoded and all(p.get(f) for f in ("locus", "signal", "closure")):
            continue
        if recursive is not None:
            rec = p.get("recursive")
            rec_str = "yes" if rec is True else ("no" if rec is False else str(rec))
            if rec_str != recursive:
                continue
        if has_code and not p.get("code"):
            continue
        yr = _paper_year(p)
        if year_from is not None and (yr is None or yr < year_from):
            continue
        if year_to is not None and (yr is None or yr > year_to):
            continue
        if audit_level is not None and (audit_levels or {}).get(p.get("key")) != audit_level:
            continue
        if kw:
            haystack = " ".join(
                str(p.get(f, "")) for f in ("key", "short", "title", "authors", "venue", "note")
            ).lower()
            if kw not in haystack:
                continue
        results.append(p)
    return results


def sort_papers(papers: list[dict[str, Any]], sort_by: str = "date", reverse: bool = True) -> list[dict[str, Any]]:
    """Sort matching papers deterministically by date, key, or title."""
    if sort_by == "key":
        return sorted(papers, key=lambda p: p.get("key", ""), reverse=reverse)
    if sort_by == "title":
        return sorted(papers, key=lambda p: str(p.get("title", "")).lower(), reverse=reverse)
    return sorted(papers, key=lambda p: (str(p.get("date", "")), p.get("key", "")), reverse=reverse)


def format_results(
    hits: list[dict[str, Any]],
    total_count: int,
    *,
    fmt: str = "table",
    cache: dict[str, Any] | None = None,
) -> str:
    """Render search hits as table text, JSON, Markdown bullet list, keys, or BibTeX."""
    if fmt == "json":
        return json.dumps(hits, indent=2, ensure_ascii=False)
    if fmt == "keys":
        return "\n".join(p["key"] for p in hits)
    if fmt == "markdown":
        return "\n".join(build_readme.entry(p) for p in hits)
    if fmt == "bib":
        ver_cache = cache or {}
        return "\n".join(export_bib.to_bib(p, ver_cache.get(p["key"], {})) for p in hits).rstrip()
    lines = []
    for p in hits:
        short = f"[{p['short']}] " if p.get("short") else ""
        lines.append(f"{p['key']:<24} {p.get('date', ''):<10} {short}{p['title']}")
    lines.append(f"\nMatched {len(hits)} / {total_count} entries")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Search and filter data/papers.yaml.")
    ap.add_argument("-q", "--keyword", help="Case-insensitive substring search in key, title, short, authors, venue, note")
    ap.add_argument("--key", action="append", default=[], help="Match exact paper key(s)")
    ap.add_argument("--section", help="Exact section id or top-level prefix (e.g. rsi or ai4ai.kernels)")
    ap.add_argument("--scope", choices=("core-rsi", "core-ai4ai", "support", "background"))
    ap.add_argument("--locus")
    ap.add_argument("--signal")
    ap.add_argument("--closure")
    ap.add_argument("--recursive", choices=("yes", "partial", "no", "na"))
    ap.add_argument("--year-from", type=int)
    ap.add_argument("--year-to", type=int)
    ap.add_argument("--has-code", action="store_true", help="Only return entries with a repository/code link")
    ap.add_argument("--uncoded", action="store_true", help="Only return entries missing locus, signal, or closure")
    ap.add_argument("--provenance", choices=("primary", "secondary"), help="Filter by source provenance")
    ap.add_argument("--audit-level", choices=("E0", "E1", "E2", "E3"), help="Filter by evidence audit level")
    ap.add_argument("--sort", choices=("date", "key", "title"), default="date")
    ap.add_argument("--asc", action="store_true", help="Sort ascending (oldest first for dates; default for key/title)")
    ap.add_argument("--desc", action="store_true", help="Sort descending (newest first for dates; Z-A for key/title)")
    ap.add_argument("--limit", type=int, help="Cap returned results")
    ap.add_argument("--count", action="store_true", help="Print only the count of matching entries")
    ap.add_argument("--format", choices=("table", "json", "markdown", "keys", "bib"), default="table")
    args = ap.parse_args()

    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    audit_levels = {}
    if args.audit_level:
        audit = common.load_yaml(common.AUDIT_PATH, default={})
        audit_levels = {r["key"]: r.get("level", "") for r in audit.get("records", []) if r.get("key")}

    hits = filter_papers(
        papers,
        keyword=args.keyword,
        section=args.section,
        scope=args.scope,
        locus=args.locus,
        signal=args.signal,
        closure=args.closure,
        recursive=args.recursive,
        year_from=args.year_from,
        year_to=args.year_to,
        has_code=args.has_code,
        uncoded=args.uncoded,
        provenance=args.provenance,
        keys=set(args.key) if args.key else None,
        audit_levels=audit_levels,
        audit_level=args.audit_level,
    )
    if args.count:
        print(len(hits))
        return

    if args.asc:
        reverse = False
    elif args.desc:
        reverse = True
    else:
        reverse = args.sort == "date"
    ordered = sort_papers(hits, sort_by=args.sort, reverse=reverse)
    if args.limit is not None and args.limit >= 0:
        ordered = ordered[: args.limit]
    cache = common.load_json(common.CACHE_PATH, default={}) if args.format == "bib" else None
    output = format_results(ordered, len(papers), fmt=args.format, cache=cache)
    if output:
        print(output)


if __name__ == "__main__":
    main()
