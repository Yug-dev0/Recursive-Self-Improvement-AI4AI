#!/usr/bin/env python3
"""Export enriched structured dataset snapshots combining papers, verification, and audit data.

    python3 scripts/export_data.py --out /tmp/papers.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any

try:
    from scripts import common
except ImportError:
    import common


def build_enriched_records(
    papers: list[dict[str, Any]],
    taxonomy: list[dict[str, Any]],
    cache: dict[str, Any],
    audit: dict[str, Any],
) -> list[dict[str, Any]]:
    """Combine each entry in `papers.yaml` with taxonomy part, verification, and evidence-audit fields."""
    part_of = common.section_to_part(taxonomy)
    audit_by_key = {rec["key"]: rec for rec in audit.get("records", []) if rec.get("key")}
    enriched = []
    for p in sorted(papers, key=lambda item: item["key"]):
        ver = cache.get(p["key"], {})
        aud = audit_by_key.get(p["key"], {})
        closure = p.get("closure")
        try:
            c_class = common.closure_class(closure) if closure else None
        except ValueError:
            c_class = None
        enriched.append({
            "key": p["key"],
            "short": p.get("short"),
            "title": p["title"],
            "authors": p.get("authors"),
            "venue": p.get("venue"),
            "date": str(p.get("date", "")),
            "year": int(str(p.get("date", ""))[:4]) if str(p.get("date", ""))[:4].isdigit() else None,
            "arxiv": p.get("arxiv"),
            "doi": p.get("doi"),
            "url": p.get("url"),
            "code": p.get("code"),
            "part": part_of.get(p.get("section", "")),
            "section": p.get("section"),
            "subgroup": p.get("subgroup"),
            "scope": p.get("scope"),
            "locus": p.get("locus"),
            "signal": p.get("signal"),
            "recursive": p.get("recursive"),
            "closure": closure,
            "closure_class": c_class,
            "provenance": p.get("provenance", "primary"),
            "verification_status": ver.get("status", "unverified"),
            "verification_method": ver.get("method"),
            "verification_similarity": ver.get("similarity"),
            "evidence_level": aud.get("level"),
            "evidence_outcome": aud.get("outcome"),
            "note": p.get("note"),
        })
    return enriched


def main() -> None:
    ap = argparse.ArgumentParser(description="Export enriched literature records as JSON.")
    ap.add_argument("--out", default="-", help="Output path or '-' for stdout")
    args = ap.parse_args()

    taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    cache = common.load_json(common.CACHE_PATH, default={})
    audit = common.load_yaml(common.AUDIT_PATH, default={})
    records = build_enriched_records(papers, taxonomy, cache, audit)

    payload = json.dumps(records, indent=2, ensure_ascii=False)
    if args.out == "-":
        print(payload)
    else:
        common.write_text_atomic(pathlib.Path(args.out), payload + "\n")
        print(f"wrote {len(records)} records to {args.out}")


if __name__ == "__main__":
    main()
