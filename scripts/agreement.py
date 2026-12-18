#!/usr/bin/env python3
"""Closure-coding agreement check: draw a stratified sample, then score a second coder against the stored codes.

    python scripts/agreement.py sample     # writes data/agreement/items.csv (no codes) and stored_codes.csv
    python scripts/agreement.py score      # compares data/agreement/coder2.csv with stored_codes.csv

The sample is stratified by the top-level part of data/taxonomy.yaml. Each part receives a share of the 60 items
proportional to the square root of its size (largest remainders), so that small parts such as RSI in agents are not
left with one or two items, and items are drawn within each part with a fixed seed. items.csv holds only what the
second coder may see: short name, title, venue, date, and note. stored_codes.csv keeps the codes as they stood when
the sample was drawn, so the comparison stays reproducible after corrections are applied to papers.yaml.

Codes are compared on the closure class (none, parametric, procedural, pipeline, na; a set with any procedural
member is procedural) and, as a stricter statistic, on the exact closure value.
"""
import argparse
import collections
import csv
import json
import math
import random

try:
    from scripts import common
except ImportError:
    import common

ROOT = common.ROOT
OUT = common.AGREEMENT_DIR
SEED = 20260930
SIZE = 60
CLASSES = common.CLOSURE_CLASSES


def closure_class(value):
    return common.closure_class(value)


def allocate(sizes, total):
    """Largest-remainder allocation of `total` proportional to sqrt(size)."""
    weights = {k: math.sqrt(n) for k, n in sizes.items()}
    scale = total / sum(weights.values())
    raw = {k: w * scale for k, w in weights.items()}
    alloc = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - alloc[k], reverse=True)[: total - sum(alloc.values())]:
        alloc[k] += 1
    return alloc


def sample():
    taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
    papers = common.load_yaml(common.PAPERS_PATH, default=[])
    part_of = common.section_to_part(taxonomy)
    by_part = collections.defaultdict(list)
    for p in papers:
        by_part[part_of[p["section"]]].append(p)
    alloc = allocate({k: len(v) for k, v in by_part.items()}, SIZE)
    rng = random.Random(SEED)
    chosen = []
    for top in taxonomy:  # fixed order, so the draw depends only on the seed and the data
        pool = sorted(by_part[top["id"]], key=lambda p: p["key"])
        chosen += [(top["id"], p) for p in rng.sample(pool, alloc[top["id"]])]
    rng.shuffle(chosen)  # present items in random order, not grouped by part
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "short", "title", "venue", "date", "note"])
        for i, (_, p) in enumerate(chosen, 1):
            w.writerow([i, p.get("short", ""), p["title"], p.get("venue", ""), p.get("date", ""), p.get("note", "")])
    with open(OUT / "stored_codes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "key", "part", "section", "closure"])
        for i, (part, p) in enumerate(chosen, 1):
            w.writerow([i, p["key"], part, p["section"], p["closure"]])
    print("allocation:", alloc)
    print(f"wrote {OUT / 'items.csv'} and {OUT / 'stored_codes.csv'} ({len(chosen)} items, seed {SEED})")


def kappa(pairs, labels):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    pe = sum(ca[l] * cb[l] for l in labels) / n ** 2
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def _read_csv_map(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: r for r in csv.DictReader(f)}


def compute_metrics():
    """Return structured inter-coder agreement metrics and confusion matrix."""
    stored = _read_csv_map(OUT / "stored_codes.csv")
    second = _read_csv_map(OUT / "coder2.csv")
    items = _read_csv_map(OUT / "items.csv")
    missing = set(stored) - set(second)
    if missing:
        raise SystemExit(f"coder2.csv lacks items {sorted(missing, key=int)}")
    pairs = [(closure_class(stored[i]["closure"]), closure_class(second[i]["closure"])) for i in stored]
    po, k = kappa(pairs, CLASSES)
    exact = sum(stored[i]["closure"].strip() == second[i]["closure"].strip() for i in stored)
    loops = [(a, b) for a, b in pairs if a != "na" and b != "na"]
    po2, k2 = kappa(loops, CLASSES[:4]) if loops else (0.0, float("nan"))
    recur = [(a != "none", b != "none") for a, b in loops]
    po3, k3 = kappa(recur, (True, False)) if recur else (0.0, float("nan"))
    conf = collections.Counter(pairs)
    disagreements = []
    for i in sorted(stored, key=int):
        if stored[i]["closure"].strip() != second[i]["closure"].strip():
            disagreements.append({
                "item": int(i),
                "key": stored[i]["key"],
                "stored": stored[i]["closure"],
                "second": second[i]["closure"],
                "short": items[i]["short"],
                "rationale": second[i].get("rationale", ""),
            })
    return {
        "total_items": len(pairs),
        "class_agreement": round(po, 4),
        "cohens_kappa": round(k, 4),
        "exact_agreement": exact,
        "loop_items": len(loops),
        "loop_agreement": round(po2, 4),
        "loop_kappa": round(k2, 4),
        "recursive_agreement": round(po3, 4),
        "recursive_kappa": round(k3, 4),
        "confusion": {a: {b: conf[(a, b)] for b in CLASSES} for a in CLASSES},
        "disagreements": disagreements,
    }


def validate_adjudication():
    """Verify every row in adjudication.csv references a valid sampled item and key."""
    adj_path = OUT / "adjudication.csv"
    if not adj_path.exists():
        return []
    stored = _read_csv_map(OUT / "stored_codes.csv")
    with open(adj_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    errors = []
    for r in rows:
        item = r.get("item", "")
        if item not in stored:
            errors.append(f"adjudication item {item!r} not found in stored_codes.csv")
        elif r.get("key") != stored[item]["key"]:
            errors.append(f"adjudication item {item!r} key {r.get('key')!r} != {stored[item]['key']!r}")
        for col in ("stored", "second", "resolved"):
            try:
                closure_class(r.get(col, ""))
            except ValueError as exc:
                errors.append(f"adjudication item {item!r} {col}: {exc}")
    return errors


def score(as_json=False):
    m = compute_metrics()
    if as_json:
        print(json.dumps({**m, "adjudication_errors": validate_adjudication()}, indent=2))
        return
    print(f"items: {m['total_items']}; class agreement {m['class_agreement']:.3f}; Cohen's kappa {m['cohens_kappa']:.3f}; "
          f"exact closure agreement {m['exact_agreement']}/{m['total_items']}")
    if m["loop_items"]:
        print(f"items both coders treat as loops: {m['loop_items']}; agreement {m['loop_agreement']:.3f}; kappa {m['loop_kappa']:.3f}")
        print(f"recursive (nonempty) vs empty among those loops: agreement {m['recursive_agreement']:.3f}; kappa {m['recursive_kappa']:.3f}")
    print("confusion (rows: stored code, columns: second coder):")
    print("            " + " ".join(f"{c[:10]:>10}" for c in CLASSES))
    for a in CLASSES:
        print(f"{a:>11} " + " ".join(f"{m['confusion'][a][b]:>10}" for b in CLASSES))
    print("disagreements:")
    for d in m["disagreements"]:
        print(f"  {d['item']:>2} {d['key']}: stored {d['stored']!r}, second {d['second']!r} | {d['short']} | {d['rationale']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("sample", "score"))
    ap.add_argument("--json", action="store_true", help="Emit score summary as JSON")
    args = ap.parse_args()
    sample() if args.step == "sample" else score(as_json=args.json)


if __name__ == "__main__":
    main()
