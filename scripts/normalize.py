#!/usr/bin/env python3
"""Clean data/papers.yaml using verification results.

1. Where verification found the same paper under its official title (status check or mismatch,
   but the official title is contained in ours or matches after removing our annotations),
   adopt the official title and author list.
2. Re-key entries whose key starts with "anon" using the verified first author.
3. Merge duplicates that share an arXiv ID or a normalized official title.

    python scripts/normalize.py [--dry-run]
Run scripts/verify.py afterwards; changed titles are re-verified automatically.
"""
import argparse
import re
import unicodedata

try:
    from scripts import common
except ImportError:
    import common

ROOT = common.ROOT
PAPERS = common.PAPERS_PATH
CACHE = common.CACHE_PATH
STOP = {"a", "an", "the", "on", "of", "for", "to", "in", "and", "with", "via", "is", "are", "do", "does",
        "can", "towards", "toward", "from", "at", "by", "we", "what", "when", "how", "why", "your", "our"}


def fold(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", fold(t).lower()).strip()


def strip_annotations(t):
    t = re.sub(r"\s*\((?:originally|earlier title|arXiv|arXiv version|retitled|follow-up|PhD thesis|[A-Z][a-z]+ et al\.)[^)]*\)", "", t)
    return t.split(" / ")[0].split("; ")[0].strip(' "')


def same_paper(ours, found):
    a, b = norm(strip_annotations(ours)), norm(found)
    if not a or not b:
        return False
    expand = lambda s: s.replace("llms", "large language models").replace("llm", "large language model").replace(
        " rl ", " reinforcement learning ").replace("asi", "artificial super intelligence")
    return a in b or b in a or expand(a) == expand(b) or expand(a) in expand(b) or norm(ours).startswith(b)


def key_for(p, authors):
    first = authors[0].split() if authors and authors[0].split() else []
    last = re.sub(r"[^a-z]", "", fold(first[-1]).lower()) if first else "anon"
    year = re.search(r"(?:19|20)\d\d", p.get("venue", "") or "") or re.search(r"(?:19|20)\d\d", str(p.get("date", "")))
    word = next((w.lower() for w in re.findall(r"[A-Za-z0-9]+", fold(p["title"])) if w.lower() not in STOP), "paper")
    return f"{last}{year.group(0) if year else '0000'}{word}"


def propagate_audit_renames(renamed, audit_path=None):
    """Update keys in `evidence_audit.yaml` when entries are rekeyed or merged."""
    target = audit_path or common.AUDIT_PATH
    if not renamed or not target.exists():
        return 0
    audit = common.load_yaml(target, default={})
    updated = 0
    for rec in audit.get("records", []):
        old_key = rec.get("key")
        if old_key in renamed:
            rec["key"] = renamed[old_key]
            updated += 1
    if updated:
        common.save_yaml(target, audit)
    return updated


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    papers = common.load_yaml(PAPERS, default=[])
    cache = common.load_json(CACHE, default={})
    keys = {p["key"] for p in papers}
    renamed = {}

    for p in papers:
        v = cache.get(p["key"], {})
        if v.get("status") in ("check", "mismatch") and v.get("title") and same_paper(p["title"], v["title"]):
            print(f"title  {p['key']}: {p['title'][:60]!r} -> {v['title'][:60]!r}")
            p["title"] = v["title"]
            if v.get("authors"):
                p["authors"] = ", ".join(v["authors"])
        if p["key"].startswith("anon") and v.get("authors"):
            new = key_for(p, v["authors"])
            base, n = new, 0
            while new in keys:
                n += 1
                new = f"{base}{chr(ord('a') + n - 1)}"
            print(f"rekey  {p['key']} -> {new}")
            keys.discard(p["key"])
            keys.add(new)
            renamed[p["key"]] = new
            p["key"] = new

    merged, seen = [], {}
    for p in papers:
        ids = [("arxiv", p["arxiv"])] if p.get("arxiv") else []
        ids.append(("title", norm(p["title"])))
        hit = next((seen[i] for i in ids if i in seen), None)
        if hit is not None:
            keep = merged[hit]
            print(f"merge  {p['key']} into {keep['key']}")
            for field in ("code", "arxiv", "venue", "note", "short"):
                if not keep.get(field) and p.get(field):
                    keep[field] = p[field]
            renamed[p["key"]] = keep["key"]
            continue
        for i in ids:
            seen[i] = len(merged)
        merged.append(p)

    print(f"{len(papers)} -> {len(merged)} entries; {len(renamed)} keys renamed or merged")
    if not args.dry_run:
        common.save_yaml(PAPERS, merged)
        common.save_json(common.DATA_DIR / "key_renames.json", renamed, indent=1, sort_keys=False)
        propagate_audit_renames(renamed)


if __name__ == "__main__":
    main()
