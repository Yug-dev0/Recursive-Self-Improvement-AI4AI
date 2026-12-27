"""Live integration tests checking README.md against data/papers.yaml."""
from __future__ import annotations

import re
import unittest

from scripts import build_readme, common


class TestLiveReadmeSync(unittest.TestCase):
    def test_live_dataset_passes_validation(self) -> None:
        taxonomy, papers = build_readme.load()
        errors = build_readme.validate(taxonomy, papers)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_live_readme_matches_rendered_output(self) -> None:
        taxonomy, papers = build_readme.load()
        rendered = build_readme.render(taxonomy, papers)
        current = common.read_text(common.README_PATH)
        strip_badge = lambda s: re.sub(r"badge/updated-\d{4}-\d{2}-\d{2}", "badge/updated-DATE", s)
        self.assertEqual(strip_badge(current), strip_badge(rendered))
