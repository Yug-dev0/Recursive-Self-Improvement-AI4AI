"""Unit tests for LaTeX escaping, venue mapping, and author formatting in scripts/export_bib.py."""
from __future__ import annotations

import unittest

from scripts import export_bib


class TestExportBibUnit(unittest.TestCase):
    def test_tex_escapes_special_chars_and_unicode(self) -> None:
        self.assertEqual(export_bib.tex("R&D 100% → ×2"), r"R\&D 100\% $\rightarrow$ $\times$2")

    def test_split_venue(self) -> None:
        self.assertEqual(export_bib.split_venue("ICLR 2025"), ("ICLR", "2025"))
        self.assertEqual(export_bib.split_venue("Findings of ACL 2024"), ("Findings of ACL", "2024"))
        self.assertEqual(export_bib.split_venue("Unpublished"), ("Unpublished", None))

    def test_clean_names_and_org_detection(self) -> None:
        self.assertEqual(export_bib.clean_names(["nvidia", "Jane", "Doe"]), ["NVIDIA", "Jane Doe"])
        self.assertTrue(export_bib.is_org("Anthropic Research"))
        self.assertFalse(export_bib.is_org("Jane Doe"))
        self.assertEqual(export_bib.brace_hyphen("Huan-ang Chen"), "{Huan-ang} Chen")

    def test_authors_field_doi_vs_arxiv_precedence(self) -> None:
        paper = {"authors": "Alice Smith, Bob Jones", "doi": "10.1000/xyz"}
        ver = {"status": "ok", "method": "arxiv", "authors": ["Wrong Order"]}
        self.assertEqual(export_bib.authors_field(paper, ver), "Alice Smith and Bob Jones")

        arxiv_paper = {"authors": "Fallback Name"}
        self.assertEqual(export_bib.authors_field(arxiv_paper, ver), "Wrong Order")

        org_paper = {"authors": "DeepMind Team"}
        self.assertEqual(export_bib.authors_field(org_paper, {}), "{DeepMind Team}")

    def test_to_bib_variants_and_balanced_braces(self) -> None:
        conf = {
            "key": "smith2025stop",
            "title": "Test & Loop",
            "authors": "Jane Smith",
            "venue": "ICLR 2025",
            "arxiv": "2501.00001",
            "url": "https://arxiv.org/abs/2501.00001",
        }
        bib_conf = export_bib.to_bib(conf, {})
        self.assertTrue(bib_conf.startswith("@inproceedings{smith2025stop,"))
        self.assertIn("International Conference on Learning Representations", bib_conf)
        self.assertTrue(export_bib.has_balanced_braces(bib_conf))

        book = {
            "key": "kaufman1993origins",
            "title": "The Origins of Order",
            "authors": "Stuart A. Kauffman",
            "bibtype": "book",
            "publisher": "Oxford University Press",
            "isbn": "978-0195079517",
            "date": "1993",
            "url": "https://example.org/book",
        }
        bib_book = export_bib.to_bib(book, {})
        self.assertTrue(bib_book.startswith("@book{kaufman1993origins,"))
        self.assertIn("isbn", bib_book)
        self.assertTrue(export_bib.has_balanced_braces(bib_book))
        self.assertFalse(export_bib.has_balanced_braces("@misc{bad, title = {unclosed}"))
