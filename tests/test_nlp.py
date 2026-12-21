"""R21/R22. Policy checks use unrelated inventory and controlled score vectors."""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from neat import handlers, nlp, store
from tests import relay_cases
from tests.test_discovery import item


MATRIX_SHA256 = "974ed79caa1a11695963eb49186283fbe536534727715356f44fe26726ecf757"
EMPTY = ("abstained", [])
POOL = [dict(item("brake interval", "brake interval: wait 5 seconds at the gate."), document="handbook"),
        item("north gate", "north gate: cedar boards before the bridge."),
        item("south gate", "south gate: slate panels after the bridge."),
        dict(item("door control", "door control: See L5A."), see="L5A", document="handbook"),
        dict(item("L5A", "Figure L5A: Open hatch.", "figure"), document="plates"),
        dict(item("L5B", "Figure L5B: Closed hatch.", "figure"), document="plates"),
        item("W9", "Table W9: Store inventory. Towels 6", "table")]


class Policy(unittest.TestCase):
    def test_frozen_matrix(self):
        self.assertEqual(sha256(Path(relay_cases.__file__).read_bytes()).hexdigest(), MATRIX_SHA256)
        rows = relay_cases.DEV + relay_cases.HOLDOUT
        self.assertEqual((len(relay_cases.DEV), len(relay_cases.HOLDOUT)), (20, 16))
        self.assertEqual(len({tuple(re.findall("[a-z0-9]+", q.lower())) for q, _, _ in rows}), 36)

    def test_inventory_references_and_redirect_constraints(self):
        for q, key in [("Where does the handbook's door control point in the plates?", "door control"),
                       ("Which drawing does door control refer to?", "door control"),
                       ("Do you have the caption for fig L5A?", "L5A")]:
            self.assertEqual(nlp.select(q, POOL, None), ("sources", [(key, "reference")]))
        for q in ("table L5A", "figure door control", "which chart does door control link to?",
                  "which drawing does door control lead to in the handbook?", "L5A or L5B", "l5a-3",
                  "L5X", "Show L5A, W9 and L5A", "find L5B and K0", "crop L5A", "explain L5A",
                  "interpret L5A", "show plate L5B(j)", "compare figures L5A and W9"):
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, POOL, Mock(side_effect=AssertionError)), EMPTY)

    def test_clarify_exclude_and_coordinate(self):
        self.assertEqual(nlp.select("What is the fort's gate made of?", POOL, None),
                         ("ambiguous", ["north gate", "south gate"]))
        self.assertEqual(nlp.select("I noted L5. What drawing is it?", POOL, None),
                         ("ambiguous", ["L5A", "L5B"]))
        for q in ("show west gate", "show north or south gates", "compare south and south gates",
                  "not north gate", "show north gate, not south gate, not L5B", "what is not open?",
                  "without bolted hatch", "show gate except south gate", "show north gate, not W9"):
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, POOL, None), EMPTY)
        for q, keys in [
            ("Compare south and north gates", ["south gate", "north gate"]),
            ("The gate on the north side, not the south. What material?", ["north gate"]),
            ("Which gate is upstream of the bridge?", ["north gate"]),
            ("Show the unlatched hatch rather than the shut hatch", ["L5A"]),
            ("Which drawing shows the hatch bolted closed instead of open?", ["L5B"]),
            ("Find W9, L5A and L5B", ["W9", "L5A", "L5B"]),
            ("Find W9 and W9", ["W9"]),
            ("Show W9 and list the count of each item", ["W9"]),
        ]:
            with self.subTest(q=q):
                result = nlp.select(q, POOL, None)
                self.assertEqual([key for key, _ in result[1]], keys)

    def test_type_checks_and_unrelated_numbers(self):
        for q in ("How many seconds for door control?", "How many parts in L5A?",
                  "What pressure does brake interval need?", "When does brake interval begin?",
                  "How many minutes for the north gate?", "How far is L5A?", "What torque for W9?",
                  "How long is the south gate?", "What voltage is the north gate?"):
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, POOL, None), EMPTY)
        for q in ("How long should I wait at brake interval?", "How many seconds at brake interval?",
                  "How many towels in W9?"):
            self.assertTrue(nlp.select(q, POOL, None)[1])
        data = [item("cold pool", "cold pool: 20 degrees at noon. Length 8 m. Opens Monday at 10:30.")]
        for q in ("When does cold pool open?", "What is the length of cold pool?"):
            self.assertTrue(nlp.select(q, data, None)[1])
        self.assertEqual(nlp.select("What is the pressure of cold pool?", data, None), EMPTY)

    def test_unknown_span_cannot_hide_behind_a_valid_mention(self):
        for q in ("show W9 with L5A2", "open W9 with K0_Q", "W9 and W9-A",
                  "compare L5A, W9 and L5A(J", "L5A and L5A/7", "show L5A or L5",
                  "show figures L5A and W9", "show L5A, not L5B. Also find W9."):
            self.assertEqual(nlp.select(q, POOL, None), EMPTY, q)

    def test_explicit_unit_and_item_require_compatible_support(self):
        objects = [item("brace", "brace: may weigh 3 kg and stand for 10 seconds.")]
        for q in ("How many cm is brace?", "How many cycles does brace last?",
                  "When does brace start?", "How many hours for brace?"):
            self.assertEqual(nlp.select(q, objects, None), EMPTY, q)
        self.assertEqual(nlp.select("How many spacers in W9?", POOL, None), EMPTY)
        self.assertTrue(nlp.select("How many kg for brace?", objects, None)[1])
        self.assertTrue(nlp.select("What voltage for relay?", [item("relay", "relay: 5V.")], None)[1])

    def test_different_terminal_competition_and_invalid_scores(self):
        # A literal target and its alias cannot erase each other's margin.
        for scores in ([.1], [.2] * 6 + [float("nan")], [1.1] * 7, [True] * 7):
            with self.assertRaises(ValueError):
                nlp.select("bronze handle", POOL, lambda *_: scores)
        near = [.3, .3, .3, .855, .85, .80, .1]
        self.assertEqual(nlp.select("bronze handle", POOL, lambda *_: near),
                         ("candidates", [("door control", "semantic")]))
        near[5] = .84
        self.assertEqual(nlp.select("bronze handle", POOL, lambda *_: near), EMPTY)

    def test_missing_error_detail_and_ranker_override(self):
        for response in (None, [], {"Error": None}, {"Error": []}):
            self.assertIsNone(store._error(Mock(response=response)))
        with patch.dict(os.environ, {"NEAT_MODEL_DIR": ""}):
            self.assertIsNone(handlers._default_ranker())
        with patch.dict(os.environ, {"NEAT_MODEL_DIR": "out/models"}), patch("neat.rank.scorer") as make:
            handlers._scorer.cache_clear()
            try:
                self.assertIs(handlers._default_ranker(), handlers._default_ranker())
                make.assert_called_once()
            finally:
                handlers._scorer.cache_clear()

    @unittest.skipUnless(os.getenv("NEAT_RANK_TEST") == "1", "local E5")
    def test_real_reusable_ranker(self):
        # The native runtimes need ONNX initialized before Docling on Windows.
        code = """
from unittest.mock import patch
from neat import rank
with patch.object(rank, '_read', wraps=rank._read) as read:
    score = rank.scorer()
    quotes = ['Sunlit garden.', 'Books in the library.']
    first = score('flowers outside', quotes)
    second = score('bookshelves', quotes)
    if not (first[0] > first[1] and second[1] > second[0] and read.call_count == 2):
        raise RuntimeError("scorer verification or reuse")
"""
        subprocess.run([sys.executable, "-B", "-c", code], check=True, timeout=120)
