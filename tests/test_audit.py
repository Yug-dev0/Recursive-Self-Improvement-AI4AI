"""Unit and live-dataset tests for scripts/audit.py."""
from __future__ import annotations

import unittest

from scripts import audit


class TestAudit(unittest.TestCase):
    def test_audit_evidence_detects_summary_mismatch_and_bad_outcome(self) -> None:
        papers = [{"key": "k1"}]
        bad_audit = {
            "audit": {"summary": {"E0": [], "E1": [], "E2": ["k1"], "E3": []}},
            "records": [
                {
                    "key": "k1",
                    "level": "E1",
                    "outcome": "bogus",
                    "loops": [{"name": "loop"}],
                    "evidence_of_reuse_or_fixity": {"quote": "reused"},
                }
            ],
        }
        errors, warnings = audit.audit_evidence(papers, bad_audit)
        self.assertEqual(warnings, [])
        self.assertTrue(any("invalid outcome" in e for e in errors))
        self.assertTrue(any("summary[E1]" in e for e in errors))

    def test_audit_excluded_flags_collision(self) -> None:
        errors, _ = audit.audit_excluded(
            [{"key": "dup"}],
            [{"key": "dup", "title": "T", "excluded_reason": "dup"}],
        )
        self.assertTrue(any("still present in papers.yaml" in e for e in errors))

    def test_live_dataset_passes_non_strict_audit(self) -> None:
        report = audit.run_audit(strict=False)
        self.assertEqual(report["errors"], [], "\n".join(report["errors"]))
