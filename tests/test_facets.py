"""R18. Policy tests with unrelated synthetic names and controlled score vectors."""
from hashlib import sha256
from pathlib import Path
import re
import unittest
from unittest.mock import Mock

from neat.facets import select
from tests.bench_cases import DEV, HOLDOUT
from tests.test_discovery import item


POOL = [item("north gate", "north gate: cedar boards."),
        item("south gate", "south gate: slate panels."),
        item("L5A", "Figure L5A: Open hatch.", "figure"),
        item("L5B", "Figure L5B: Bolted hatch.", "figure"),
        item("W9", "Table W9: Store inventory.", "table")]
EMPTY = ("abstained", [])


class Facets(unittest.TestCase):
    def test_matrix_unchanged_and_disjoint(self):
        raw = Path(__file__).with_name("bench_cases.py").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "9ba1664f33dc1438635e028fab9253dd99d74c655afcd8d16b7d43617405708e")
        forms = {tuple(re.findall("[a-z0-9]+", q.lower())) for q, _, _ in DEV + HOLDOUT}
        self.assertEqual((len(DEV), len(HOLDOUT), len(forms)), (20, 15, 35))

    def test_supported_exclusions_require_two_distinct_literal_matches(self):
        rank = Mock(side_effect=AssertionError)
        self.assertEqual(select("Show south gate, not north gate", POOL, rank),
                         ("sources", [("south gate", "reference")]))
        self.assertEqual(select("Show open hatch rather than bolted hatch.", POOL, rank),
                         ("candidates", [("L5A", "lexical")]))
        for text in ("not south gate", "Open hatch, not missing hatch", "neither open nor bolted",
                     "Show north gate, not north gate", "open hatch rather than south gate",
                     "show gate, not north gate", "south gate, not north gate and open hatch",
                     "without bolted hatch", "show open hatch, not open hatch, not bolted hatch",
                     "show bolted hatch instead", "what is not open?", "show L5A or L5B"):
            with self.subTest(text=text):
                self.assertEqual(select(text, POOL, rank), EMPTY)

    def test_shared_component_and_literal_lists(self):
        rank = Mock(side_effect=AssertionError)
        self.assertEqual(select("show gate", POOL, rank),
                         ("ambiguous", ["north gate", "south gate"]))
        self.assertEqual(select("compare south and north gates", POOL, rank),
                         ("sources", [("south gate", "reference"), ("north gate", "reference")]))
        for text in ("show L5B, W9, L5A", "find L5B, W9 and L5A", "show L5B, W9, and L5A"):
            self.assertEqual(select(text, POOL, rank), ("sources", [
                ("L5B", "reference"), ("W9", "reference"), ("L5A", "reference")]))
        for text in ("compare west and north gates", "show L5B, L5X and W9",
                     "show L5B, L5A, W9, north gate", "show L5A,,W9",
                     "compare south and south gates", "compare figures L5B, W9 and L5A",
                     "show L5B, L5A and L5B", "show west gate"):
            with self.subTest(text=text):
                self.assertEqual(select(text, POOL, rank), EMPTY)

    def test_trailing_punctuation_does_not_open_a_new_list(self):
        # A comma after the last coordinated clause can introduce an adjunct.
        # Preserve the original natural-language lookup without losing hard IDs.
        for query in ("Show cedar boards and slate panels, please.",
                      "Show cedar boards versus slate panels, please."):
            self.assertEqual(select(query, POOL, None), ("candidates", [
                ("north gate", "lexical"), ("south gate", "lexical")]))
        for query in ("compare L5A and W9, L5X", "show cedar boards and slate panels, L5X"):
            self.assertEqual(select(query, POOL, None), EMPTY)

    def test_list_intent_keeps_semantic_thresholds_and_kind(self):
        for best, second in [(.79, .5), (.85, .84)]:
            self.assertEqual(select("find the list of equipment", POOL,
                                    lambda *_: [second, .4, .3, .2, best]), EMPTY)
        self.assertEqual(select("find the list of equipment", POOL,
                                lambda *_: [.4, .3, .1, .2, .85]),
                         ("candidates", [("W9", "semantic")]))
        self.assertEqual(select("find the list of equipment", POOL,
                                lambda *_: [.4, .3, .85, .2, .1]), EMPTY)
        self.assertEqual(select("equipment", POOL, lambda *_: [.4, .3, .1, .2, .85]), EMPTY)
        with self.assertRaises(ValueError):
            select("list of equipment", POOL, lambda *_: [float("nan")] * 5)
