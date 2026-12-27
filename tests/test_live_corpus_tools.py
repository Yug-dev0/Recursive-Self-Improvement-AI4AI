"""Live corpus tests exercising stats, query, and export_data across all 603 papers."""
from __future__ import annotations

import csv
import io
import json
import unittest

from scripts import common, export_data, query, stats


class TestLiveCorpusTools(unittest.TestCase):
    def test_live_stats_invariants(self) -> None:
        taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
        papers = common.load_yaml(common.PAPERS_PATH, default=[])
        cache = common.load_json(common.CACHE_PATH, default={})
        audit = common.load_yaml(common.AUDIT_PATH, default={})

        summary = stats.collect_all_stats(taxonomy, papers, cache, audit)
        self.assertEqual(summary["total"], len(papers))
        self.assertEqual(sum(p["count"] for p in summary["parts"]), len(papers))
        self.assertEqual(sum(summary["scopes"].values()), len(papers))
        self.assertEqual(summary["completeness"]["fully_coded"], len(papers))

    def test_live_query_and_export_roundtrip(self) -> None:
        taxonomy = common.load_yaml(common.TAXONOMY_PATH, default=[])
        papers = common.load_yaml(common.PAPERS_PATH, default=[])
        cache = common.load_json(common.CACHE_PATH, default={})
        audit = common.load_yaml(common.AUDIT_PATH, default={})

        core_rsi = query.filter_papers(papers, scope="core-rsi")
        self.assertGreater(len(core_rsi), 100)
        self.assertTrue(all(p["scope"] == "core-rsi" for p in core_rsi))

        records = export_data.build_enriched_records(papers, taxonomy, cache, audit)
        self.assertEqual(len(records), len(papers))
        jsonl_lines = export_data.render_jsonl(records).splitlines()
        self.assertEqual(len(jsonl_lines), len(papers))
        self.assertEqual(json.loads(jsonl_lines[0])["key"], records[0]["key"])

        csv_rows = list(csv.DictReader(io.StringIO(export_data.render_csv(records))))
        self.assertEqual(len(csv_rows), len(papers))
        ris = export_data.render_ris(records[:5])
        self.assertEqual(ris.count("ER  - "), 5)
