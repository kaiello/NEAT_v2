"""R13/R14 pure routing checks. These fake scores test policy only."""
from hashlib import sha256
from pathlib import Path
import re
import unittest
from unittest.mock import Mock

from neat.discovery import select
from tests.semantic_cases import DEV, HOLDOUT


def item(key, text, kind="definition"):
    return {"key": key, "kind": kind, "parts": [{"quote": text}]}


ASSETS = [item("low tide", "low tide: the shallowest water."),
          item("M22A", "Figure M22A: Bright silver fish.", "figure"),
          item("M22B", "Figure M22B: Golden fish.", "figure"),
          item("K2", "Table K2: Nets and floats.", "table")]


class Policy(unittest.TestCase):
    def test_matrix_is_frozen_without_overlap(self):
        raw = Path(__file__).with_name("semantic_cases.py").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "7282d737436b678a8132855e73039e53e5dfb6f5cb98c3e1da1e7ee0a7614245")
        forms = {tuple(re.findall(r"[a-z0-9]+", q.lower())) for q, _, _ in DEV + HOLDOUT}
        self.assertEqual(len(forms), 28)

    def test_only_whole_literal_keys_win(self):
        rank = Mock(side_effect=AssertionError)
        self.assertEqual(select("please open figure m22a.", ASSETS, rank),
                         ("sources", [("M22A", "reference")]))
        self.assertEqual(select("compare low tide and table k2.", ASSETS, rank),
                         ("sources", [("low tide", "reference"), ("K2", "reference")]))
        self.assertEqual(select("show m22", ASSETS, rank), ("ambiguous", ["M22A", "M22B"]))
        for text in ["table m22a", "open m22c", "interpret m22b", "m22a and k0",
                     "zoom into panel m22a", "m22a or m22b", "find m22a-2", "m22a(j)",
                     "compare m22a and m22b and k2 and low tide", "explain the drawing",
                     "show definition m22a", "text k2", "compare figures m22a and k2"]:
            with self.subTest(text=text):
                self.assertEqual(select(text, ASSETS, rank), ("abstained", []))

    def test_typed_redirect_must_end_in_the_requested_kind(self):
        alias = dict(item("net count", "net count: See K2."), see="K2")
        for kind, expected in (("table", ("sources", [("net count", "reference")])),
                               ("figure", ("abstained", []))):
            self.assertEqual(select(f"which {kind} does net count reference",
                                    ASSETS + [alias], None), expected)
        self.assertEqual(select("table net count", ASSETS + [alias], None), ("abstained", []))

    def test_semantic_floor_and_margin(self):
        for scores in [[.12, .71, .19, .01], [.81, .82, .02, .21], [.8, .8, .8, .8]]:
            self.assertEqual(select("metallic swimmer", ASSETS, lambda *_: scores),
                             ("abstained", []))
        self.assertEqual(select("metallic swimmer", ASSETS, lambda *_: [.4, .9, .65, .6]),
                         ("candidates", [("M22A", "semantic")]))
        for bad in [[.99], [.8, .7, float("nan"), .4], [.8, .7, 2., .4]]:
            with self.assertRaises(ValueError):
                select("metallic swimmer", ASSETS, lambda *_: bad)

    def test_lexical_support_precedes_semantic_distractor(self):
        self.assertEqual(select("silver fish", ASSETS, lambda *_: [.99, .61, .6, .6]),
                         ("candidates", [("M22A", "lexical")]))
        self.assertEqual(select("fish", ASSETS, None),
                         ("candidates", [("M22A", "lexical"), ("M22B", "lexical")]))
        self.assertEqual(select("price of a silver fish", ASSETS, None), ("abstained", []))

    def test_incomplete_or_contradictory_comparison(self):
        for q in ("compare m22a and missing chart", "fish but not silver", "silver fish and",
                  "m22a except k2", "figure m22a and image k2"):
            self.assertEqual(select(q, ASSETS, None), ("abstained", []))

    def test_typos_cannot_override_declared_type(self):
        self.assertEqual(select("which image shows the golden fish", ASSETS,
                                Mock(side_effect=AssertionError)), ("abstained", []))
