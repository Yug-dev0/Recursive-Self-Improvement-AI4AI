"""Unit and live-data tests for scripts/agreement.py."""
from __future__ import annotations

import unittest

from scripts import agreement


class TestAgreement(unittest.TestCase):
    def test_allocate_sums_to_requested_total(self) -> None:
        sizes = {"a": 100, "b": 25, "c": 9, "d": 4}
        alloc = agreement.allocate(sizes, 20)
        self.assertEqual(sum(alloc.values()), 20)
        self.assertGreater(alloc["a"], alloc["d"])

    def test_kappa_perfect_and_partial(self) -> None:
        po, k = agreement.kappa([("none", "none"), ("na", "na"), ("parametric", "parametric")], ("none", "na", "parametric"))
        self.assertEqual(po, 1.0)
        self.assertEqual(k, 1.0)

    def test_live_agreement_metrics_and_adjudication_valid(self) -> None:
        metrics = agreement.compute_metrics()
        self.assertEqual(metrics["total_items"], 60)
        self.assertGreater(metrics["cohens_kappa"], 0.85)
        self.assertEqual(agreement.validate_adjudication(), [])
