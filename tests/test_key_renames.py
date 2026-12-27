"""Tests verifying historical key renames in data/key_renames.json are consistent."""
from __future__ import annotations

import unittest

from scripts import common


class TestKeyRenames(unittest.TestCase):
    def test_key_renames_point_to_known_keys_without_stale_originals(self) -> None:
        renames = common.load_json(common.DATA_DIR / "key_renames.json", default={})
        papers = common.load_yaml(common.PAPERS_PATH, default=[])
        excluded = common.load_yaml(common.EXCLUDED_PATH, default=[])
        active_keys = {p["key"] for p in papers}
        known_keys = active_keys | {e["key"] for e in excluded}

        self.assertIsInstance(renames, dict)
        for old_key, new_key in renames.items():
            self.assertNotIn(old_key, active_keys, f"old key {old_key!r} still active in papers.yaml")
            self.assertIn(new_key, known_keys, f"renamed target {new_key!r} missing from papers and excluded archives")
