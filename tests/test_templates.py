"""Tests validating Markdown templates used to generate README.md."""
from __future__ import annotations

import unittest

from scripts import common


class TestTemplates(unittest.TestCase):
    def test_header_and_footer_placeholders_and_structure(self) -> None:
        header = common.read_text(common.TEMPLATES_DIR / "header.md")
        footer = common.read_text(common.TEMPLATES_DIR / "footer.md")

        self.assertIn("{{TOTAL}}", header)
        self.assertIn("{{VERIFIED}}", header)
        self.assertIn("{{MANUAL}}", header)
        self.assertIn("{{UPDATED}}", header)
        self.assertIn("assets/banner.png", header)
        self.assertIn("CONTRIBUTING.md", footer)
        self.assertIn("LICENSE", footer)
