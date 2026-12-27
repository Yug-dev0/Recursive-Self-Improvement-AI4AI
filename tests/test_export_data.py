"""Unit tests for enriched JSON, JSONL, CSV, and RIS exports in scripts/export_data.py."""
from __future__ import annotations

import csv
import io
import json
import unittest

from scripts import export_data


class TestExportData(unittest.TestCase):
    def test_build_and_render_all_formats(self) -> None:
        taxonomy = [{"id": "rsi", "title": "RSI", "children": [{"id": "rsi.a", "title": "Sec A"}]}]
        papers = [
            {
                "key": "smith2025loop",
                "short": "Loop",
                "title": "Recursive Loop",
                "authors": "Jane Smith, John Doe",
                "venue": "ICLR 2025",
                "date": "2025-02",
                "arxiv": "2502.00001",
                "url": "https://arxiv.org/abs/2502.00001",
                "section": "rsi.a",
                "scope": "core-rsi",
                "locus": "weights",
                "signal": "execution",
                "recursive": "yes",
                "closure": "P proc",
                "note": "Test note.",
            }
        ]
        cache = {"smith2025loop": {"status": "ok", "method": "arxiv", "similarity": 1.0}}
        audit = {"records": [{"key": "smith2025loop", "level": "E2", "outcome": "positive"}]}

        records = export_data.build_enriched_records(papers, taxonomy, cache, audit)
        self.assertEqual(records[0]["part"], "rsi")
        self.assertEqual(records[0]["evidence_level"], "E2")
        self.assertEqual(records[0]["closure_class"], "procedural")

        envelope = json.loads(export_data.render_json(records, taxonomy=taxonomy))
        self.assertEqual(envelope["count"], 1)

        jsonl_lines = export_data.render_jsonl(records).strip().splitlines()
        self.assertEqual(len(jsonl_lines), 1)
        self.assertEqual(json.loads(jsonl_lines[0])["key"], "smith2025loop")

        csv_rows = list(csv.DictReader(io.StringIO(export_data.render_csv(records))))
        self.assertEqual(csv_rows[0]["verification_status"], "ok")

        ris = export_data.render_ris(records)
        self.assertIn("TY  - CPAPER", ris)
        self.assertIn("AU  - Jane Smith", ris)
        self.assertIn("ER  - ", ris)
