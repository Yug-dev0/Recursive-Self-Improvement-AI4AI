"""Unit tests for scripts/common.py helpers."""
from __future__ import annotations

import pathlib
import tempfile
import unittest

from scripts import common


class TestClosureHelpers(unittest.TestCase):
    def test_parse_closure_valid_variants(self) -> None:
        self.assertEqual(common.parse_closure("none"), ((), "none"))
        self.assertEqual(common.parse_closure("pipeline"), ((), "pipeline"))
        self.assertEqual(common.parse_closure("na"), ((), "na"))
        self.assertEqual(common.parse_closure("P param"), (("P",), "param"))
        self.assertEqual(common.parse_closure("P,V param"), (("P", "V"), "param"))
        self.assertEqual(common.parse_closure("P,V,U proc"), (("P", "V", "U"), "proc"))

    def test_parse_closure_rejects_invalid_variants(self) -> None:
        for bad in ("", "unknown", "X param", "P,P param", "P", "param", "P,V"):
            with self.subTest(bad=bad):
                self.assertIsNone(common.parse_closure(bad))

    def test_closure_class_and_expected_recursive(self) -> None:
        self.assertEqual(common.closure_class("P,V param"), "parametric")
        self.assertEqual(common.closure_class("V proc"), "procedural")
        self.assertEqual(common.closure_class("pipeline"), "pipeline")
        self.assertEqual(common.closure_class("none"), "none")
        self.assertEqual(common.closure_class("na"), "na")

        self.assertEqual(common.expected_recursive("none"), "no")
        self.assertEqual(common.expected_recursive("P param"), "partial")
        self.assertEqual(common.expected_recursive("P proc"), "yes")
        self.assertEqual(common.expected_recursive("pipeline"), "yes")
        self.assertEqual(common.expected_recursive("na"), "na")

        with self.assertRaises(ValueError):
            common.closure_class("bogus")


class TestAtomicIOHelpers(unittest.TestCase):
    def test_yaml_and_json_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            yml = root / "nested" / "sample.yaml"
            jsn = root / "nested" / "sample.json"
            payload = [{"key": "a2026t", "title": "Ünicode → Test"}]
            common.save_yaml(yml, payload)
            common.save_json(jsn, {"ok": payload})
            self.assertEqual(common.load_yaml(yml), payload)
            self.assertEqual(common.load_json(jsn), {"ok": payload})
            self.assertEqual(common.load_json(root / "missing.json", default={"x": 1}), {"x": 1})

    def test_taxonomy_maps(self) -> None:
        tax = [
            {"id": "part1", "title": "Part One", "children": [{"id": "part1.a", "title": "A"}]},
            {"id": "part2", "title": "Part Two", "children": [{"id": "part2.b", "title": "B"}]},
        ]
        self.assertEqual(set(common.leaf_map(tax)), {"part1.a", "part2.b"})
        self.assertEqual(common.section_to_part(tax), {"part1.a": "part1", "part2.b": "part2"})
