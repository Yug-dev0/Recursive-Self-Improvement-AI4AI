"""Unit tests for filtering, sorting, and formatting in scripts/query.py."""
from __future__ import annotations

import json
import unittest

from scripts import query


def _sample_papers():
    return [
        {
            "key": "zhang2025darwin",
            "short": "DGM",
            "title": "Darwin Godel Machine",
            "authors": "Jenny Zhang, Jeff Clune",
            "venue": "arXiv 2025",
            "date": "2025-05",
            "url": "https://arxiv.org/abs/2505.22954",
            "code": "https://github.com/jennyzzt/dgm",
            "section": "rsi.self-modifying",
            "scope": "core-rsi",
            "locus": "scaffold",
            "signal": "execution",
            "recursive": "yes",
            "closure": "P proc",
            "provenance": "primary",
            "note": "Self-modifying coding agent.",
        },
        {
            "key": "old2022baseline",
            "title": "Fixed Prompt Note",
            "authors": "Bob Smith",
            "venue": "Blog",
            "date": "2022-03",
            "url": "https://example.org/post",
            "section": "background.context",
            "scope": "background",
            "recursive": "no",
            "closure": "none",
            "provenance": "secondary",
        },
    ]


class TestQuery(unittest.TestCase):
    def test_multi_facet_filtering(self) -> None:
        papers = _sample_papers()
        self.assertEqual(len(query.filter_papers(papers, keyword="godel", section="rsi", has_code=True)), 1)
        self.assertEqual(len(query.filter_papers(papers, year_from=2023, year_to=2025)), 1)
        self.assertEqual(len(query.filter_papers(papers, uncoded=True, provenance="secondary")), 1)
        self.assertEqual(len(query.filter_papers(papers, audit_levels={"zhang2025darwin": "E1"}, audit_level="E1")), 1)

    def test_sorting_and_output_formats(self) -> None:
        papers = _sample_papers()
        by_key = query.sort_papers(papers, sort_by="key", reverse=False)
        self.assertEqual([p["key"] for p in by_key], ["old2022baseline", "zhang2025darwin"])

        self.assertEqual(query.format_results(by_key, 2, fmt="keys"), "old2022baseline\nzhang2025darwin")
        parsed = json.loads(query.format_results(by_key, 2, fmt="json"))
        self.assertEqual(len(parsed), 2)
        self.assertIn("[[Code]](https://github.com/jennyzzt/dgm)", query.format_results(papers[:1], 2, fmt="markdown"))
        self.assertIn("@misc{old2022baseline,", query.format_results(papers[1:], 2, fmt="bib"))
