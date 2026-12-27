"""Live integration tests verifying rsi-ai4ai.bib matches export_bib output."""
from __future__ import annotations

import re
import unittest

from scripts import common, export_bib


class TestLiveBibExport(unittest.TestCase):
    def test_live_bib_matches_generated_output(self) -> None:
        papers = common.load_yaml(common.PAPERS_PATH, default=[])
        cache = common.load_json(common.CACHE_PATH, default={})
        rendered = export_bib.render_bib(papers, cache)
        committed = common.read_text(common.BIB_PATH)
        self.assertEqual(committed, rendered)

    def test_live_bib_entries_balanced_and_complete(self) -> None:
        papers = common.load_yaml(common.PAPERS_PATH, default=[])
        committed = common.read_text(common.BIB_PATH)
        self.assertTrue(export_bib.has_balanced_braces(committed))
        headers = re.findall(r"^@\w+\{([^,]+),", committed, flags=re.MULTILINE)
        self.assertEqual(len(headers), len(papers))
        self.assertEqual(set(headers), {p["key"] for p in papers})
