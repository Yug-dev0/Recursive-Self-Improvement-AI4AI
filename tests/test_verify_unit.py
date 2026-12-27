"""Unit tests for title normalization, similarity scoring, and cache pruning in scripts/verify.py."""
from __future__ import annotations

import unittest

from scripts import verify


class TestVerifyHelpers(unittest.TestCase):
    def test_norm_and_similarity_and_status(self) -> None:
        self.assertEqual(verify.norm("Self-Refine: Iterative!"), "self refine iterative")
        self.assertEqual(verify.similarity("Self-Refine", "Self Refine"), 1.0)
        self.assertEqual(verify.status_for(0.95), "ok")
        self.assertEqual(verify.status_for(0.8), "check")
        self.assertEqual(verify.status_for(0.4), "mismatch")

    def test_prune_cache_removes_only_orphaned_keys(self) -> None:
        cache = {"keep1": {"status": "ok"}, "orphan1": {"status": "ok"}, "orphan2": {"status": "manual"}}
        papers = [{"key": "keep1"}]
        removed = verify.prune_cache(cache, papers)
        self.assertEqual(sorted(removed), ["orphan1", "orphan2"])
        self.assertEqual(cache, {"keep1": {"status": "ok"}})
