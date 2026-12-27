"""Unit tests for README formatting and rendering helpers in scripts/build_readme.py."""
from __future__ import annotations

import unittest

from scripts import build_readme


class TestBuildReadmeFormatting(unittest.TestCase):
    def test_slug_matches_github_anchors(self) -> None:
        self.assertEqual(build_readme.slug("RSI in Weights (Models That Improve)"), "rsi-in-weights-models-that-improve")
        self.assertEqual(build_readme.slug("Surveys & Position Papers"), "surveys-position-papers")

    def test_short_authors_formats_one_two_many(self) -> None:
        self.assertEqual(build_readme.short_authors(""), "")
        self.assertEqual(build_readme.short_authors("Anthropic"), "Anthropic")
        self.assertEqual(build_readme.short_authors("Eric Zelikman et al."), "Eric Zelikman et al.")
        self.assertEqual(build_readme.short_authors("Alice Smith, Bob Jones"), "Alice Smith and Bob Jones")
        self.assertEqual(build_readme.short_authors("Alice Smith, Bob Jones, Carol Lee"), "Alice Smith et al.")

    def test_entry_renders_paper_and_link_badges(self) -> None:
        paper = {
            "key": "zelikman2024stop",
            "short": "STOP",
            "title": "Self-Taught Optimizer",
            "authors": "Eric Zelikman, Eliana Lorch, Lester Mackey",
            "venue": "COLM 2024",
            "date": "2023-10",
            "arxiv": "2310.02304",
            "url": "https://arxiv.org/abs/2310.02304",
            "code": "https://github.com/microsoft/stop",
            "locus": "scaffold",
            "signal": "execution",
            "recursive": "yes",
            "note": "Improves its own scaffolding.",
        }
        rendered = build_readme.entry(paper)
        self.assertIn("**STOP**: Self-Taught Optimizer.", rendered)
        self.assertIn("*Eric Zelikman et al.*, COLM 2024", rendered)
        self.assertIn("[[Paper]](https://arxiv.org/abs/2310.02304)", rendered)
        self.assertIn("[[Code]](https://github.com/microsoft/stop)", rendered)
        self.assertIn("`Scaffold/Code` `Execution / tests` 🔁", rendered)
        self.assertNotIn("🆕", rendered)
        self.assertIn("<sub>Improves its own scaffolding.</sub>", rendered)

    def test_entry_marks_recent_blog_as_link_and_new(self) -> None:
        post = {
            "key": "org2026post",
            "title": "Frontier Safety Update",
            "authors": "OpenAI",
            "venue": "Blog",
            "date": "2026-08",
            "url": "https://example.org/blog/safety",
        }
        rendered = build_readme.entry(post)
        self.assertIn("[[Link]](https://example.org/blog/safety) 🆕", rendered)

    def test_verification_counts_and_render(self) -> None:
        taxonomy = [{"id": "s", "title": "Surveys", "blurb": "Intro", "children": [{"id": "s.rsi", "title": "RSI"}]}]
        papers = [
            {
                "key": "a2025x",
                "title": "Paper A",
                "authors": "Alice",
                "venue": "arXiv 2025",
                "date": "2025-01",
                "url": "https://arxiv.org/abs/2501.00001",
                "section": "s.rsi",
                "scope": "support",
                "closure": "na",
                "recursive": "na",
            },
            {
                "key": "b2025y",
                "title": "Post B",
                "authors": "Bob",
                "venue": "Blog",
                "date": "2025-02",
                "url": "https://example.org/post-b",
                "section": "s.rsi",
                "scope": "support",
                "verify": "skip",
            },
        ]
        cache = {"a2025x": {"status": "ok"}, "b2025y": {"status": "manual"}}
        self.assertEqual(build_readme.verification_counts(papers, cache), (1, 1))
        text = build_readme.render(taxonomy, papers, cache=cache)
        self.assertIn("## Surveys", text)
        self.assertIn("### RSI", text)
        self.assertIn("Post B", text)
