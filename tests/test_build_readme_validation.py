"""Unit tests for schema, closure, and duplicate validation in scripts/build_readme.py."""
from __future__ import annotations

import unittest

from scripts import build_readme


def _tax():
    return [
        {
            "id": "rsi",
            "title": "RSI",
            "children": [
                {
                    "id": "rsi.adapt",
                    "title": "Self-Adaptation",
                    "subgroups": [{"id": "recursive", "title": "Rec"}, {"id": "fixed", "title": "Fixed"}],
                }
            ],
        }
    ]


def _base_paper(**overrides):
    p = {
        "key": "doe2025loop",
        "title": "Self-Updating Loop",
        "authors": "Jane Doe",
        "venue": "ICLR 2025",
        "date": "2025-04",
        "arxiv": "2504.00001",
        "url": "https://arxiv.org/abs/2504.00001",
        "section": "rsi.adapt",
        "scope": "core-rsi",
        "locus": "weights",
        "signal": "execution",
        "closure": "P param",
        "recursive": "partial",
    }
    p.update(overrides)
    return p


class TestBuildReadmeValidation(unittest.TestCase):
    def test_valid_paper_produces_no_errors(self) -> None:
        self.assertEqual(build_readme.validate(_tax(), [_base_paper()]), [])

    def test_rejects_bad_closure_or_recursive_mismatch(self) -> None:
        err_syntax = build_readme.validate(_tax(), [_base_paper(closure="invalid-closure")])
        self.assertTrue(any("invalid closure syntax" in e for e in err_syntax))

        err_mismatch = build_readme.validate(_tax(), [_base_paper(closure="P proc", recursive="no")])
        self.assertTrue(any("implies recursive='yes'" in e for e in err_mismatch))

    def test_rejects_bad_date_and_urls(self) -> None:
        err = build_readme.validate(
            _tax(),
            [_base_paper(date="April 2025", url="ftp://example.org/p", code="javascript:alert(1)")],
        )
        self.assertTrue(any("invalid date format" in e for e in err))
        self.assertTrue(any("url must use http:// or https://" in e for e in err))
        self.assertTrue(any("code url must use http:// or https://" in e for e in err))

    def test_rejects_duplicate_identifier_unless_companion(self) -> None:
        p1 = _base_paper(key="first2025a")
        p2 = _base_paper(key="second2025b")
        dup_errs = build_readme.validate(_tax(), [p1, p2])
        self.assertTrue(any("same arxiv" in e for e in dup_errs))

        comp = _base_paper(key="blog2025b", note="Companion to first2025a. Overview post.")
        self.assertEqual(build_readme.validate(_tax(), [p1, comp]), [])
