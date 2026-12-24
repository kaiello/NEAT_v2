"""R71. Public controls independent of native ordering and embedding weights."""
import unittest

from .selection import select


def asset(key, *quotes, kind="figure"):
    parts = [dict(id=f"{key}-{i}", page=1, quote=q) for i, q in enumerate(quotes)]
    return dict(key=key, id="asset-" + key, document="atlas", parts=parts, kind=kind)


class Nomination(unittest.TestCase):
    def test_native_keys_change_the_decision(self):
        items = [asset("A1", "Figure A1: White cover."), asset("A2", "Figure A2: Green cover.")]
        q = "Show the green cover drawing"
        self.assertEqual(select(q, items, ["A1"]), ("abstained", []))
        status, picks = select(q, items, ["A2"])
        self.assertEqual((status, picks[0].key, picks[0].support), ("sources", "A2", ("A2-0",)))

    def test_budget_after_discovery_and_hidden_competitor(self):
        items = [asset(f"B{i}", "Figure B: Gear.") for i in range(110)]
        q = "Find the blue cover drawing"
        items.append(asset("A1", "Figure A1: Blue cover."))
        self.assertEqual(select(q, items, ["A1"])[0], "sources")
        items.append(asset("A2", "Figure A2: Blue cover."))
        self.assertEqual(select(q, items, ["A1"]), ("abstained", []))
        self.assertEqual(select(q, items, ["A2", "A1"]), ("ambiguous", ["A1", "A2"]))
        for key in ["A3", "A4"]:
            items.append(asset(key, f"Figure {key}: Blue cover."))
        self.assertEqual(select(q, items, ["A1", "A2", "A3", "A4"]), ("abstained", []))

    def test_no_family_guess_or_omitted_alternative(self):
        items = [asset(key, f"Figure {key}: Cover.") for key in ("B1A", "B1B")]
        self.assertEqual(select("B1", items, ["B1A"]), ("abstained", []))
        self.assertEqual(select("B1C", items, ["B1A", "B1B"]), ("abstained", []))
        self.assertEqual(select("B1A", items, ["B1B", "B1A"])[1][0].key, "B1A")

    def test_scalar_witness_and_percent(self):
        good = asset("T2", "Table T2: Tool kit.", "Pins 4", kind="table")
        self.assertEqual(select("How many pins in T2?", [good], ["T2"])[0], "sources")
        for q in ("Show T2 pins 4%", "Show T2 pins 4 percent", "What is the weight of pins in T2?"):
            self.assertEqual(select(q, [good], ["T2"]), ("abstained", []))
        for header, row in (("Percentage", "Pins 4"), ("Kit", "Pins 4%"), ("Kit", "Pins 4 kg")):
            item = asset("T2", "Table T2: " + header, row, kind="table")
            self.assertEqual(select("How many pins in T2?", [item], ["T2"]), ("abstained", []))

    def test_ordered_caption(self):
        items = [asset("C9", "Figure C9: Arrow on the dial.")]
        self.assertEqual(select("Find the arrow on the dial figure", items, ["C9"])[0], "sources")
        for q in ("Show the dial on the arrow figure", "Find the arrow in the dial drawing",
                  "Show the arrow behind the dial figure", "What is the angle of C9?"):
            self.assertEqual(select(q, items, ["C9"]), ("abstained", []))

    def test_prepositions_and_negation_cannot_move_between_objects(self):
        for query, caption in (("Show the arrow on the dial figure", "Arrow is not on the dial."),
                               ("Find the red dial figure", "Red arrow on a blue dial."),
                               ("Show the arrow on the dial figure", "Arrow beneath a stop on the dial.")):
            item = asset("C5", "Figure C5: " + caption)
            self.assertEqual(select(query, [item], ["C5"]), ("abstained", []))
        note = asset("lamp note", "The amber lamp stays on before startup.", kind="text")
        for when in ("at", "on", "after"):
            question = f"Which passage mentions an amber light {when} startup?"
            self.assertEqual(select(question, [note], ["lamp note"]), ("abstained", []))

    def test_page_number_is_not_a_count_and_duplicate_rows_veto(self):
        items = [asset("T1", "Table T1: Kit.", "Pins 4", kind="table")]
        self.assertEqual(select("Show pins from page 4 in T1", items, ["T1"]), ("abstained", []))
        items.append(asset("T2", "Table T2: Kit.", "Pins 3", "Pins 8", kind="table"))
        self.assertEqual(select("Which table lists pins?", items, ["T1"]), ("abstained", []))

    def test_literal_punctuation_and_exact_budget(self):
        items = [asset("D1", "Figure D1: Card."), asset("D1.", "Figure D1.: Cover.")]
        self.assertEqual(select("D1.", items, ["D1.", "D1"])[1][0].key, "D1.")
        long = asset("C1", *["Figure C1: Card."] * 97)
        self.assertEqual(select("C1", [long], ["C1"]), ("abstained", []))

    def test_only_context_preserving_vocabulary_and_typed_prefix(self):
        items = [asset("D1A", "Figure D1A: Closed latch."), asset("D1B", "Figure D1B: Open latch.")]
        self.assertEqual(select("Find the bolted latch drawing", items, ["D1A"]), ("abstained", []))
        self.assertEqual(select("Show figure D1", items, ["D1A", "D1B"]), ("ambiguous", ["D1A", "D1B"]))
        self.assertEqual(select("Show table D1", items, ["D1A", "D1B"]), ("abstained", []))
        kit = asset("T1", "Table T1: Kit.", "Pins 2", kind="table")
        self.assertEqual(select("Show T1 row 2 pins", [kit], ["T1"]), ("abstained", []))

    def test_redirect_binds_documents_to_opposite_ends(self):
        edge = dict(asset("index term", "index term: See D1.", kind="definition"),
                    see="D1", document="guide")
        items = [edge, asset("D1", "Figure D1: Cover.")]
        for origin, destination, expected in (("guide", "atlas", "sources"),
                                              ("atlas", "guide", "abstained"),
                                              ("guide", "guide", "abstained")):
            text = f"Where does index term from the {origin} point in the {destination}?"
            self.assertEqual(select(text, items, ["index term"])[0], expected)

    def test_route_budget_counts_distinct_owners(self):
        from .selection import within_budget

        items = [asset(f"B{i}", "Figure B: Wheel.") for i in range(9)]
        self.assertFalse(within_budget(items))
        common = asset("C9", *["Figure C9: Wheel."] * 52)
        self.assertTrue(within_budget([common, common]))
