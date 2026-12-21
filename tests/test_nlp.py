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


class EvidenceRequirements(unittest.TestCase):
    """R25. A genuine value elsewhere cannot support the requested attribute."""

    def test_named_quantity_must_match_one_numbered_line(self):
        table = dict(key="Z7", kind="table", parts=[dict(quote=t) for t in (
            "Table Z7: Dock supplies.", "Brass hooks 4", "Steel pegs 2", "Nylon ropes",
            "Pins Z123", "Safety boxes 8", "Pulleys 3", "Spare parts 1")])
        for form in ("How many", "How many of the", "What is the quantity of", "Count of"):
            for subject in ("brass hook", "steel pegs", "safety box", "pulley"):
                q = f"{form} {subject} in Z7?"
                self.assertTrue(nlp.select(q, [table], None)[1], q)
            for subject in ("brass pegs", "steel hooks", "brass parts", "nylon ropes",
                            "dock supplies", "pins", "nylon pegs", "plates"):
                q = f"{form} {subject} in Z7?"
                self.assertEqual(nlp.select(q, [table], None), EMPTY, q)
        for q in ("How many of each component are in Z7?", "What is the count of each item in Z7?",
                  "List Z7 and the quantity of each part."):
            self.assertTrue(nlp.select(q, [table], None)[1], q)
        self.assertEqual(nlp.select("How many of each item in Z7?", [dict(
            table, parts=[dict(quote="Table Z7: Dock supplies."), dict(quote="Pins Z12")])], None), EMPTY)

    def test_current_symbol_and_adjective_are_distinct(self):
        for current in ("2 a day", "250 ma", "7 MA", "10 volts", "8 mA", "2.5A", "4 amperes", "6 amps"):
            inventory = [item("note", "note: " + current + ".")]
            valid = current in ("8 mA", "2.5A", "4 amperes", "6 amps")
            for q in ("What current for note?", "What current is note rated for?",
                      "What is the current of note?", "How many amps does note draw?"):
                self.assertEqual(bool(nlp.select(q, inventory, None)[1]), valid, (q, current))
            self.assertTrue(nlp.select("Show the current note.", inventory, None)[1])
        inventory = POOL + [item("P3", "Table P3: Gate kit. Bolts 4", "table")]
        self.assertEqual(nlp.select("Show the current gate kit.", inventory, None)[1], [("P3", "lexical")])
        self.assertEqual(nlp.select("Show the current gate.", inventory, None)[0], "ambiguous")

    def test_document_boundary_applies_to_the_correct_end(self):
        for prep in ("in", "within", "to", "into"):
            for q in (f"From the handbook, where does door control point {prep} the plates?",
                      f"Which figure does door control from handbook refer {prep} plates?"):
                self.assertEqual(nlp.select(q, POOL, None), ("sources", [("door control", "reference")]), q)
            for q in (f"From plates where does door control point {prep} plates?",
                      f"From handbook where does door control point {prep} handbook?",
                      f"Which figure does door control reference {prep} handbook?"):
                self.assertEqual(nlp.select(q, POOL, None), EMPTY, q)
        for q in ("From handbook from plates where does door control point?",
                  "Where does door control point in plates within handbook?"):
            self.assertEqual(nlp.select(q, POOL, None), EMPTY, q)
        self.assertTrue(nlp.select("show door control from handbook", POOL, None)[1])

    def test_generic_interrogative_preserves_competitors(self):
        assets = [item("replacement part", "replacement part: the brass pin."),
                  item("seal", "seal: protects the deck.")]
        # Generic "part" overlaps the distractor. It gets the ordinary
        # .025 bonus, so a raw .05 advantage is still too small.
        self.assertEqual(nlp.select("Which part covers the floor?", assets, lambda *_: [.81, .86]), EMPTY)
        score = Mock(return_value=[.81, .88])
        self.assertEqual(nlp.select("Which part covers the floor?", assets, score)[1], [("seal", "semantic")])
        self.assertEqual(len(score.call_args.args[1]), 2)

    def test_grounded_head_does_not_exclude_a_stronger_competitor(self):
        assets = [item("fuel gauge", "fuel gauge: displays the remaining oil."),
                  item("meter", "meter: displays the water level.")]
        question = "Which gauge tells me the amount left?"
        rank = Mock(return_value=[.808, .805])
        self.assertEqual(nlp.select(question, assets, rank)[1], [("fuel gauge", "hybrid")])
        self.assertEqual(len(rank.call_args.args[1]), 2)
        self.assertEqual(nlp.select(question, assets, lambda *_: [.80, .87]), EMPTY)
        self.assertEqual(nlp.select(question, assets, lambda *_: [.78, .70]), EMPTY)

    def test_light_synonym_and_bounded_anchor_credit(self):
        assets = [item("signal", "signal: red beacon."), item("label", "label: red tag.")]
        q = "what warns at the red lamp near a crossing"
        self.assertEqual(nlp.select(q, assets, lambda *_: [.81, .80])[1], [("signal", "hybrid")])
        self.assertEqual(nlp.select(q, assets, lambda *_: [.78, .72]), EMPTY)
        self.assertEqual(nlp.select(q, assets, lambda *_: [.81, .81]), EMPTY)
        self.assertEqual(nlp.concepts("lamp beacon light"), {"light"})


class Paraphrase(unittest.TestCase):
    """R29. Visible review probes and additional independent boundary checks."""

    def test_review_pool(self):
        from tests.paraphrase_cases import POOL_CASES

        self.assertEqual(len(POOL_CASES), 19)
        for q, key in POOL_CASES:
            with self.subTest(q=q):
                expected = EMPTY if key is None else ("sources", [(key, "reference")])
                self.assertEqual(nlp.select(q, POOL, None), expected)

    def test_quantity_subjects_must_share_a_numbered_row(self):
        stock = dict(key="T7", kind="table", parts=[dict(quote=t) for t in (
            "Table T7: Tool stock.", "Large cotter pins 3\nSmall hooks 8",
            "Red hooks", "Washers R19", "Stainless blue tie rods 4")])
        for pattern in ("{} qty in T7", "What is the {} number in T7?",
                        "What number is given for {} in T7?", "Please count the {} in T7.",
                        "What quantity is recorded for {} in T7?", "Qty of {} in T7",
                        "What is the count for {} in T7?", "{} count for T7"):
            for name in ("large cotter pins", "small hooks", "stainless blue tie rod"):
                q = pattern.format(name)
                self.assertEqual(nlp.select(q, [stock], None), ("sources", [("T7", "reference")]), q)
            for name in ("large hooks", "cotter hooks", "red hooks", "washers",
                         "copper blue tie rods", "oversize stainless blue tie rods"):
                q = pattern.format(name)
                self.assertEqual(nlp.select(q, [stock], None), EMPTY, q)
        for q in ("What is the count for brake interval?", "How many items in brake interval?",
                  "Qty in brake interval?", "What number is given for brake interval?"):
            self.assertEqual(nlp.select(q, POOL, None), EMPTY, q)
        self.assertEqual(nlp.select("What is the count for T7?", [stock], None)[0], "sources")

    def test_units_and_temporal_language(self):
        for unit, fact in (("milliamperes", "9 mA"), ("milliamps", "two milliamperes"),
                           ("amperage", "0.2A"), ("kilowatts", "12 watts"),
                           ("millivolts", "two volts"), ("kilopascals", "2 kPa"),
                           ("centimeters", "5 mm"), ("celsius", "20 °C")):
            q = f"What is the reading in {unit}?"
            self.assertEqual(nlp.select(q, [item("reading", "reading: " + fact)], None)[0], "sources", q)
            self.assertEqual(nlp.select(q, [item("reading", "reading: 2 a day.")], None), EMPTY, q)
        for q in ("What amperage for brake interval?", "How many milliamps for brake interval?",
                  "What is the current rating for brake interval?"):
            self.assertEqual(nlp.select(q, POOL, None), EMPTY, q)
        for q in ("Is brake interval still current?", "Show brake interval in the current edition.",
                  "Does the brake interval remain current?"):
            self.assertEqual(nlp.select(q, POOL, None)[0], "sources", q)

    def test_qualifier_boundaries(self):
        for q, key in (("In the plates, show L5A.", "L5A"),
                       ("From the plates, show L5A.", "L5A"),
                       ("Where does door control in handbook lead into plates?", "door control"),
                       ("Which figure does door control point to within the plates?", "door control")):
            self.assertEqual(nlp.select(q, POOL, None), ("sources", [(key, "reference")]), q)
        for q in ("In the handbook, show L5A.", "From plates, show door control.",
                  "Where does door control in plates point?",
                  "Where does door control in handbook point into handbook?"):
            self.assertEqual(nlp.select(q, POOL, None), EMPTY, q)

    def test_polite_and_document_framed_counts(self):
        inventory = [dict(POOL[-1], document="store")]
        for template in ("Can you count the {} in W9?", "In the store, count the {} in W9.",
                         "What quantity is provided for {} in W9?", "Which number is noted for {} in W9?"):
            for subject, expected in (("spacers", EMPTY), ("towels", ("sources", [("W9", "reference")]))):
                q = template.format(subject)
                self.assertEqual(nlp.select(q, inventory, None), expected, q)
        self.assertTrue(nlp.select("Count in W9?", inventory, None)[1])
        self.assertEqual(nlp.select("What is the current supplied by brake interval?", POOL, None), EMPTY)


class TemporalAndPlural(unittest.TestCase):
    def test_temporal_interval(self):
        self.assertEqual(nlp.select("How long is the brake interval?", POOL, None),
                         ("sources", [("brake interval", "reference")]))
        self.assertEqual(nlp.select("How long is the north gate?", POOL, None), EMPTY)

    def test_singular_cue_for_printed_plural(self):
        self.assertEqual(nlp.select("Which gate has a cedar board?", POOL, None),
                         ("candidates", [("north gate", "lexical")]))
        self.assertEqual(nlp.select("Which gate has a board?", POOL, None),
                         ("candidates", [("north gate", "lexical")]))
        self.assertEqual(nlp.unique_cue({"panel"}, POOL[1:3]), "south gate")
        # Singular panel requests remain outside the image-routing contract.
        self.assertEqual(nlp.select("Which gate has a panel?", POOL, None), EMPTY)
        self.assertEqual(nlp.select("Show the gate", POOL, None), ("ambiguous", ["north gate", "south gate"]))
