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
