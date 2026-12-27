"""Mocked HTTP tests for arXiv Atom XML, OpenAlex lookup, and page checks in scripts/verify.py."""
from __future__ import annotations

import json
import unittest
from unittest import mock

from scripts import verify

SAMPLE_ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2310.02304v2</id>
    <published>2023-10-03T17:00:00Z</published>
    <title>Self-Taught Optimizer (STOP): Recursively Self-Improving
      Code Generation</title>
    <author><name>Eric Zelikman</name></author>
    <author><name>Eliana Lorch</name></author>
  </entry>
</feed>
"""


class TestVerifyHttpMocked(unittest.TestCase):
    def test_arxiv_batch_parses_atom_and_handles_malformed_xml(self) -> None:
        with mock.patch.object(verify, "http_get", return_value=SAMPLE_ATOM):
            res = verify.arxiv_batch(["2310.02304"])
        self.assertIn("2310.02304", res)
        self.assertEqual(res["2310.02304"]["authors"], ["Eric Zelikman", "Eliana Lorch"])
        self.assertEqual(res["2310.02304"]["date"], "2023-10-03")
        self.assertIn("Code Generation", res["2310.02304"]["title"])

        with mock.patch.object(verify, "http_get", return_value=b"<not-valid-xml"):
            self.assertEqual(verify.arxiv_batch(["2310.02304"]), {})

    def test_openalex_lookup_prefers_doi_and_reports_similarity(self) -> None:
        payload = json.dumps({
            "id": "https://openalex.org/W123",
            "doi": "https://doi.org/10.1000/test",
            "title": "Darwin Godel Machine",
            "publication_year": 2025,
            "publication_date": "2025-05-01",
            "authorships": [{"author": {"display_name": "Jenny Zhang"}}],
        }).encode("utf-8")
        with mock.patch.object(verify, "http_get", return_value=payload):
            res = verify.openalex_lookup("Darwin Godel Machine", doi="10.1000/test")
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["method"], "doi")
        self.assertEqual(res["authors"], ["Jenny Zhang"])

    def test_page_check_handles_html_pdf_and_errors(self) -> None:
        class _Resp:
            def __init__(self, ctype, data):
                self.headers = {"Content-Type": ctype}
                self._data = data

            def read(self, _n):
                return self._data

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

        paper = {"title": "Recursive Self Improvement Survey Paper", "url": "https://example.org/p"}
        with mock.patch.object(verify.urllib.request, "urlopen", return_value=_Resp("application/pdf", b"%PDF-1.7")):
            self.assertEqual(verify.page_check(paper), {"page": "pdf"})

        html_doc = b"<html><body><h1>Recursive Self Improvement Survey Paper</h1></body></html>"
        with mock.patch.object(verify.urllib.request, "urlopen", return_value=_Resp("text/html", html_doc)):
            self.assertEqual(verify.page_check(paper), {"page": "title-found"})
