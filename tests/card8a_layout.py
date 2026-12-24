"""R61/R66. Additional development controls independent of the original truth sets."""
from hashlib import sha256
from io import BytesIO
import unittest

from reportlab.pdfgen.canvas import Canvas
from neat.core import canonical
from tests.card8a_fixture import fixture
from tools.assets8a.inventory import inventory
from tools.assets8a.metrics import iou
from tools.assets8a.preview import review


def swatches():
    raw = BytesIO()
    page = Canvas(raw, pagesize=(400, 500), invariant=1)
    for n in range(3):
        page.setFillColorRGB(0, 0, 0)
        page.drawString(28, 462, "Color register  17")
        page.drawString(30, 32, "Color register  Rev 3")
        if n != 2:
            page.drawString(358, 32, "17")
        if n == 1:
            page.drawString(8, 32, "9")
        if n == 0:
            page.setFillColorRGB(1, 1, 1)
            page.rect(20, 112, 360, 320, fill=1, stroke=0)
            page.setFillColorRGB(.7, .4, .1)
            page.rect(58, 152, 284, 238, fill=1, stroke=0)
            page.drawCentredString(200, 82, "Figure W12: Swatch.")
        page.showPage()
    page.save()
    return raw.getvalue()


class Layout(unittest.TestCase):
    def test_observed_footer_number_must_be_isolated_and_unique(self):
        doc = inventory(swatches(), "garden", "v1", "swatches", "one")
        self.assertEqual([p["label"] for p in doc["pages"]], ["17", None, None])

    def test_visible_bounds_and_placement_are_separate(self):
        doc = inventory(swatches(), "garden", "v1", "swatches", "one", [1])
        item, = doc["assets"]
        self.assertGreaterEqual(iou(item["box"], [58, 152, 342, 390]), .98)
        self.assertTrue(any(p["kind"] == "vector" and p["box"] == [20, 112, 380, 432]
                            for p in doc["pages"][0]["placements"]))

    def test_missing_predecessor_keeps_identity_but_cannot_be_reviewed(self):
        args = fixture(), "garden", "v1", "manual", "one"
        full = inventory(*args, [1, 2])
        isolated = inventory(*args, [2])
        item, = isolated["assets"]
        self.assertEqual(item["id"], full["assets"][1]["id"])
        self.assertEqual(item["status"], "unresolved")
        self.assertEqual(item["reason"], "missing_predecessor")
        with self.assertRaises(ValueError):
            review(isolated, sha256(canonical(isolated)).hexdigest(), [item["id"]])

    def test_two_weak_matches_and_no_match_both_withhold_regions(self):
        doc = inventory(fixture(), "garden", "v1", "manual", "one", [8])
        self.assertEqual([a["reason"] for a in doc["assets"]], ["ambiguous", "unlocated"])
        self.assertFalse(any(a["box"] for a in doc["assets"]))

    def test_split_vector_needs_a_single_dominant_body_in_the_same_band(self):
        raw = BytesIO()
        page = Canvas(raw, pagesize=(400, 500), invariant=1)
        for body in (True, False):
            if body:
                page.rect(35, 196, 330, 230, fill=1, stroke=0)
                # A thin separate central key between the two panels and their legend.
                page.rect(120, 187, 160, 6, fill=1, stroke=0)
            page.rect(64, 123, 105, 60, fill=1, stroke=0)
            page.rect(221, 123, 105, 60, fill=1, stroke=0)
            page.drawCentredString(200, 84, "Figure M45: Diptych.")
            page.showPage()
        page.save()
        doc = inventory(raw.getvalue(), "garden", "v1", "manual", "one")
        together, separate = doc["assets"]
        self.assertGreaterEqual(iou(together["box"], [35, 123, 365, 426]), .98)
        placed = doc["pages"][0]["placements"][together["placement"]]
        self.assertEqual(len(placed["members"]), 2)
        self.assertEqual(separate["reason"], "ambiguous")
        self.assertIsNone(separate["box"])
