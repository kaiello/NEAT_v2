"""R50–R52. Independent structural challenges, separate from public truth."""
import unittest

from neat import evidence, nlp, plan


def asset(key, kind, *lines, doc="book", see=None):
    row = dict(key=key, kind=kind, document=doc,
               parts=[dict(index=i, quote=s) for i, s in enumerate(lines)])
    if see:
        row["see"] = see
    return row


class Planning(unittest.TestCase):
    def setUp(self):
        self.bank = [
            asset("A1", "figure", "Figure A1: Blue housing.", "Figure A1 (continued): Brass clip."),
            asset("R2", "table", "Table R2: Rates.", "Large copper band width 9 mm",
                  "Small copper band width 8 mm", "Large copper band depth 8 mm"),
            asset("panel latch", "definition", "panel latch: See A1.", doc="list", see="A1"),
        ]

    def test_pins_and_targets(self):
        targets = plan.parse("Open A1 and show the large band width of 9 mm in R2", nlp.Inventory(self.bank))
        self.assertEqual(len(targets), 2)
        self.assertEqual(targets[0].identifiers, ("a1",))
        self.assertEqual(targets[1].keys, ("R2",))
        self.assertIn("width", targets[1].properties)
        self.assertEqual(targets[1].values, ("9",))
        self.assertIn("mm", targets[1].units)
        target, = plan.parse("Follow panel latch from list to the figure in book", nlp.Inventory(self.bank))
        self.assertEqual((target.sources, target.destinations, target.modalities),
                         (("list",), ("book",), ("figure",)))
        target, = plan.parse("Open A1, excluding R2", nlp.Inventory(self.bank))
        self.assertIn("R2", target.exclusions)
        self.assertFalse(plan.parse("Open A1 and A1 and R2 and A1", nlp.Inventory(self.bank)))

    def test_bound_and_part_recall(self):
        bank = [asset(f"X{i}", "figure", f"Figure X{i}: Parts.") for i in range(40)]
        bank.append(asset("Final note", "text", "Final note: " + "panel " * 90 + "cobalt trolley"))
        pool = evidence.retrieve("Find the passage about a cobalt trolley", bank, None)
        self.assertLessEqual(len(pool.choices), 8)
        self.assertIn("cobalt trolley", pool.choices[0].passage)
        seen = []
        def score(q, passages):
            seen.extend(passages)
            return [1.0 if "Small" in s else 0.0 for s in passages]
        pool = evidence.retrieve("Show R2", self.bank, score)
        self.assertEqual(pool.choices[0].key, "R2")
        self.assertTrue(any("Small copper" in s and "Large copper" not in s for s in seen))
        self.assertTrue(any("Brass clip" in s and "Blue housing" not in s for s in seen))
        for bad in (float("nan"), -2, True):
            with self.assertRaises(ValueError):
                evidence.retrieve("show a band", self.bank, lambda q, items: [bad]*len(items))

    def test_compounds_refuse_partial_or_invented_proof(self):
        for q in ("Which row of R2 lists the large copper band width as 8 mm?",
                  "Show the large copper band width of 9 cm in R2",
                  "Show the blue brass housing figure", "Crop A1", "Open A1 and unknown record X99"):
            with self.subTest(q=q):
                self.assertEqual(evidence.select(q, self.bank, None), nlp.EMPTY)
        status, hits = evidence.select("Show Figure A1 and Table R2", self.bank, None)
        self.assertEqual([key for key, basis in hits], ["A1", "R2"])
        self.assertEqual(status, "sources")

    def test_above_cap_tie_cannot_become_one_answer(self):
        bank = [asset(f"M{i}", "image", f"Image M{i}: Painted cabinet.") for i in range(20)]
        self.assertEqual(evidence.select("Find the painted cabinet image", bank, None), nlp.EMPTY)
        self.assertEqual(evidence.select("Open M19", bank, None)[1][0][0], "M19")

    def test_single_view_does_not_splice_conjoined_descriptions(self):
        q = "Find the figure of the blue housing and brass clip"
        self.assertEqual(evidence.select(q, self.bank, None), nlp.EMPTY)
        combined = asset("A2", "figure", "Figure A2: Blue housing and brass clip.")
        self.assertEqual(evidence.select(q, self.bank + [combined], None)[1], [("A2", "lexical")])

    def test_value_and_unit_form_a_single_witness(self):
        base = "Show the large copper band width of "
        self.assertEqual(evidence.select(base + "9 mm in R2", self.bank, None)[1],
                         [("R2", "reference")])
        for value in ("8 mm", "9 cm", "9.5 mm", "8 cm", "9 mm excluding the large band"):
            self.assertEqual(evidence.select(base + value + " in R2", self.bank, None), nlp.EMPTY)

    def test_direct_value_has_priority_over_similar_row_and_similar_id(self):
        bank = self.bank + [asset("R20", "table", "Table R20: Rates.", "Large copper band width 8 mm")]
        rank = lambda q, rows: [1. if "R20" in row else 0. for row in rows]
        self.assertEqual(evidence.select("Show large copper band width 8 mm in R2", bank, rank), nlp.EMPTY)
        self.assertEqual(evidence.select("Show large copper band width 8 mm in R20", bank, rank)[1],
                         [("R20", "reference")])
