"""Unit tests for scripts/stats.py aggregations and formatters."""
from __future__ import annotations

import json
import unittest

from scripts import stats


class TestStats(unittest.TestCase):
    def test_core_temporal_completeness_and_markdown(self) -> None:
        taxonomy = [
            {"id": "rsi", "title": "RSI", "children": [{"id": "rsi.a", "title": "A"}]},
            {"id": "ai4ai", "title": "AI4AI", "children": [{"id": "ai4ai.b", "title": "B"}]},
        ]
        papers = [
            {
                "key": "a2024one",
                "title": "One",
                "venue": "ICLR 2024",
                "date": "2024-01",
                "arxiv": "2401.00001",
                "code": "https://github.com/org/one",
                "section": "rsi.a",
                "scope": "core-rsi",
                "locus": "weights",
                "signal": "execution",
                "recursive": "partial",
                "closure": "P param",
            },
            {
                "key": "b2025two",
                "title": "Two",
                "venue": "Blog",
                "date": "2025-06",
                "doi": "10.1000/two",
                "section": "ai4ai.b",
                "scope": "core-ai4ai",
                "recursive": "na",
                "closure": "na",
            },
        ]
        cache = {"a2024one": {"status": "ok"}, "b2025two": {"status": "manual"}}
        audit = {"records": [{"key": "a2024one", "level": "E1", "outcome": "none"}]}

        summary = stats.collect_all_stats(taxonomy, papers, cache, audit)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["with_code"], 1)
        self.assertEqual(summary["with_arxiv"], 1)
        self.assertEqual(summary["with_doi"], 1)
        self.assertEqual(summary["completeness"]["fully_coded"], 1)
        self.assertEqual(summary["evidence"]["levels"]["E1"], 1)

        # Ensure JSON serialization succeeds and Markdown includes core table rows
        parsed = json.loads(json.dumps(summary))
        self.assertEqual(parsed["closure_classes"], {"parametric": 1, "na": 1})
        md = stats.render_markdown(summary)
        self.assertIn("| RSI | 1 |", md)
        self.assertIn("`core-ai4ai`", md)
