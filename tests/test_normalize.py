"""Unit tests for annotation stripping, fuzzy matching, rekeying, and audit sync in scripts/normalize.py."""
from __future__ import annotations

import pathlib
import tempfile
import unittest

from scripts import common, normalize


class TestNormalize(unittest.TestCase):
    def test_strip_annotations_and_same_paper(self) -> None:
        raw = "AlphaEvolve (arXiv version) / Technical Report"
        self.assertEqual(normalize.strip_annotations(raw), "AlphaEvolve")
        self.assertTrue(normalize.same_paper("LLMs for AI (earlier title: Test)", "Large Language Models for AI"))
        self.assertFalse(normalize.same_paper("Totally Different Paper", "Self-Rewarding LMs"))

    def test_key_for_builds_firstauthor_year_word(self) -> None:
        p = {"title": "The Self-Taught Optimizer", "venue": "COLM 2024", "date": "2023-10"}
        self.assertEqual(normalize.key_for(p, ["Éric Zelikman"]), "zelikman2024self")
        self.assertEqual(normalize.key_for({"title": "Untitled", "date": "2025"}, []), "anon2025untitled")

    def test_propagate_audit_renames_updates_yaml_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            audit_path = pathlib.Path(tmp) / "evidence_audit.yaml"
            common.save_yaml(audit_path, {"records": [{"key": "anon2026a", "level": "E1"}, {"key": "keep", "level": "E2"}]})
            changed = normalize.propagate_audit_renames({"anon2026a": "gao2026a"}, audit_path=audit_path)
            self.assertEqual(changed, 1)
            reloaded = common.load_yaml(audit_path)
            self.assertEqual([r["key"] for r in reloaded["records"]], ["gao2026a", "keep"])
