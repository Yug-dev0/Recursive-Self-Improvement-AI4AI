"""Tests verifying image assets exist as valid PNGs and README table-of-contents anchors match headings."""
from __future__ import annotations

import re
import unittest

from scripts import build_readme, common


class TestAssetsAndAnchors(unittest.TestCase):
    def test_referenced_png_assets_exist_and_have_png_magic(self) -> None:
        readme = common.read_text(common.README_PATH)
        srcs = set(re.findall(r'src="(assets/[^"]+\.png)"', readme))
        self.assertEqual(
            srcs,
            {"assets/banner.png", "assets/overview.png", "assets/timeline.png", "assets/distribution.png"},
        )
        for rel in sorted(srcs):
            path = common.ROOT / rel
            self.assertTrue(path.exists(), f"missing asset: {rel}")
            header_bytes = path.read_bytes()[:8]
            self.assertEqual(header_bytes, b"\x89PNG\r\n\x1a\n", f"invalid PNG header: {rel}")

    def test_toc_anchors_match_rendered_headings(self) -> None:
        readme = common.read_text(common.README_PATH)
        heading_slugs = {build_readme.slug(m.group(1)) for m in re.finditer(r"^#{2,3}\s+(.+)$", readme, flags=re.M)}
        toc_links = re.findall(r"^\s*-\s+\[[^\]]+\]\(#([^)]+)\)", readme, flags=re.M)
        self.assertGreater(len(toc_links), 20)
        for anchor in toc_links:
            self.assertIn(anchor, heading_slugs, f"broken TOC anchor: #{anchor}")
