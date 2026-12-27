#!/usr/bin/env python3
"""Export enriched structured dataset snapshots combining papers, verification, and audit data.

    python3 scripts/export_data.py --out /tmp/papers.json
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import pathlib
from typing import Any

CSV_COLUMNS = (
    "key",
    "short",
    "title",
    "authors",
    "venue",
    "date",
    "year",
    "arxiv",
    "doi",
    "url",
    "code",
    "part",
    "section",
    "subgroup",
    "scope",
    "locus",
    "signal",
    "recursive",
    "closure",
    "closure_class",
    "provenance",
    "verification_status",
    "verification_method",
    "verification_similarity",
    "evidence_level",
    "evidence_outcome",
    "note",
)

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


def render_json(records: list[dict[str, Any]], taxonomy: list[dict[str, Any]] | None = None) -> str:
    """Serialize records as deterministic indented JSON, optionally including taxonomy metadata."""
    if taxonomy is None:
        return json.dumps(records, indent=2, ensure_ascii=False)
    envelope = {
        "count": len(records),
        "taxonomy": [{"id": t["id"], "title": t["title"]} for t in taxonomy],
        "records": records,
    }
    return json.dumps(envelope, indent=2, ensure_ascii=False)


def render_csv(records: list[dict[str, Any]]) -> str:
    """Serialize enriched paper records as RFC-4180 UTF-8 CSV."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for rec in records:
        row = {col: ("" if rec.get(col) is None else rec.get(col)) for col in CSV_COLUMNS}
        writer.writerow(row)
    return buf.getvalue()


def render_ris(records: list[dict[str, Any]]) -> str:
    """Serialize enriched paper records in RIS format for reference managers."""
    blocks = []
    for rec in records:
        ty = "CPAPER" if any(c in str(rec.get("venue", "")) for c in ("ICLR", "NeurIPS", "ICML", "ACL", "EMNLP", "COLM", "AAAI")) else "JOUR"
        lines = [f"TY  - {ty}", f"ID  - {rec['key']}", f"TI  - {rec['title']}"]
        for author in str(rec.get("authors") or "").split(","):
            name = author.strip()
            if name and name != "et al.":
                lines.append(f"AU  - {name}")
        if rec.get("year"):
            lines.append(f"PY  - {rec['year']}")
        if rec.get("venue"):
            lines.append(f"JO  - {rec['venue']}")
        if rec.get("doi"):
            lines.append(f"DO  - {rec['doi']}")
        if rec.get("url"):
            lines.append(f"UR  - {rec['url']}")
        if rec.get("note"):
            lines.append(f"N1  - {rec['note']}")
        for kw in (rec.get("scope"), rec.get("part"), rec.get("locus"), rec.get("signal")):
            if kw:
                lines.append(f"KW  - {kw}")
        lines.append("ER  - ")
        blocks.append("\n".join(lines))
    return "\n".join(blocks) + ("\n" if blocks else "")


def render_jsonl(records: list[dict[str, Any]]) -> str:
    """Serialize enriched paper records as newline-delimited JSON (JSONL)."""
    if not records:
        return ""
    return "\n".join(json.dumps(rec, ensure_ascii=False) for rec in records) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Export enriched literature records as JSON, JSONL, CSV, or RIS.")
    ap.add_argument("--format", choices=("json", "jsonl", "csv", "ris"), default="json")
    ap.add_argument("--scope", choices=("core-rsi", "core-ai4ai", "support", "background"), help="Filter exported records by scope")
    ap.add_argument("--part", help="Filter exported records by top-level taxonomy part id")
    ap.add_argument("--with-taxonomy", action="store_true", help="Include top-level taxonomy envelope in JSON output")
    ap.add_argument("--out", default="-", help="Output path or '-' for stdout")
    args = ap.parse_args()

    taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    cache = common.load_json(common.CACHE_PATH, default={})
    audit = common.load_yaml(common.AUDIT_PATH, default={})
    records = build_enriched_records(papers, taxonomy, cache, audit)
    if args.scope:
        records = [r for r in records if r.get("scope") == args.scope]
    if args.part:
        records = [r for r in records if r.get("part") == args.part]

    if args.format == "csv":
        payload = render_csv(records)
    elif args.format == "ris":
        payload = render_ris(records)
    elif args.format == "jsonl":
        payload = render_jsonl(records)
    else:
        payload = render_json(records, taxonomy if args.with_taxonomy else None) + "\n"

    if args.out == "-":
        print(payload, end="")
    else:
        common.write_text_atomic(pathlib.Path(args.out), payload)
        print(f"wrote {len(records)} {args.format.upper()} records to {args.out}")


if __name__ == "__main__":
    main()
