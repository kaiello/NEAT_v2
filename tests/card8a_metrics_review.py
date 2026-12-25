"""R61/R62/R66. The benchmark must independently check coverage and links.

Compare the ordered physical selection, including unnamed pages, against a
caller plan or all pages of the original. Require exact caption witnesses
and adjacent continuation endpoints with multiplicity before any approval.
Missing and surplus count unmatched triples. Duplicate and wrong-target
counts diagnose surplus triples. Report unresolved and fallback reasons
even when a placement exists. Check half-device ties and nonintegral page
extents in all four rotations independently of the production transform.
"""
from argparse import Namespace
from contextlib import closing
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import pypdfium2 as pdfium

from tests.card8a_fixture import fixture, gold
from tools.assets8a import __main__ as cli, metrics
from tools.assets8a.inventory import inventory


class Benchmark(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r1, cls.r2 = fixture(), fixture("r2")
        cls.pair = inventory(cls.r1, "pavilion", "r1", "manual", "version", [1, 2])
        cls.full = inventory(cls.r2, "pavilion", "r2", "manual", "version")

    def test_explicit_window_and_continuation_target(self):
        row = metrics.score(self.r1, self.pair, gold()[:2], pages=[1, 2])
        self.assertTrue(row["complete"])
        self.assertEqual((row["page_pixels"], row["verified_crops"]), (2, 2))
        self.assertEqual(row["relations"]["continues"]["matched"], 1)
        changed = deepcopy(self.pair)
        edge, = [e for e in changed["relations"] if e["kind"] == "continues"]
        edge["target"] = edge["source"]
        with patch.object(metrics, "review", wraps=metrics.review) as approve:
            row = metrics.score(self.r1, changed, gold()[:2], pages=[1, 2])
            approve.assert_not_called()
        self.assertFalse(row["complete"])
        self.assertEqual(row["relations"]["continues"]["wrong_target"], 1)
        self.assertEqual(row["continuations"], 0)

    def test_order_index_and_independent_pdf_count(self):
        for change in ("reverse", "duplicate", "index", "count", "plan", "unplanned"):
            doc = deepcopy(self.pair)
            if change == "reverse":
                doc["pages"].reverse()
            elif change == "duplicate":
                doc["pages"][1] = doc["pages"][0]
            elif change == "index":
                doc["pages"][0]["index"] = False
            elif change == "count":
                doc["page_count"] = doc["plan"]["page_count"] = 2
            elif change == "plan":
                doc["plan"]["pages"].reverse()
            pages = None if change == "unplanned" else [1, 2]
            with self.subTest(change=change), patch.object(metrics, "review") as approve:
                row = metrics.score(self.r1, doc, gold()[:2], pages=pages)
                self.assertFalse(row["coverage_complete"])
                self.assertFalse(row["complete"])
                approve.assert_not_called()

    def test_caption_witness_and_multiplicity(self):
        for change, missing, surplus, duplicate, wrong in (
                ("omit", 1, 0, 0, 0), ("repeat", 0, 1, 1, 0),
                ("retarget", 1, 1, 0, 1), ("source", 1, 1, 0, 0)):
            doc = deepcopy(self.pair)
            first, second = [e for e in doc["relations"] if e["kind"] == "caption"]
            if change == "omit":
                doc["relations"].remove(first)
            elif change == "repeat":
                doc["relations"].append(dict(first))
            elif change == "retarget":
                first["target"] = second["target"]
            else:
                first["source"] = "f" * 64
            with self.subTest(change=change), patch.object(metrics, "review") as approve:
                row = metrics.score(self.r1, doc, gold()[:2], pages=[1, 2])
                counts = row["relations"]["caption"]
                self.assertEqual([counts[k] for k in ("missing", "surplus", "duplicate", "wrong_target")],
                                 [missing, surplus, duplicate, wrong])
                self.assertFalse(row["complete"])
                approve.assert_not_called()

    def test_consistent_but_wrong_caption_source_and_unknown_relation(self):
        for change in ("borrow", "unknown"):
            doc = deepcopy(self.pair)
            first, second = [e for e in doc["relations"] if e["kind"] == "caption"]
            if change == "borrow":
                doc["assets"][0]["caption_ref"] = first["target"] = second["target"]
            else:
                doc["relations"].append(dict(first, kind="extra"))
            with self.subTest(change=change), patch.object(metrics, "review") as approve:
                row = metrics.score(self.r1, doc, gold()[:2], pages=[1, 2])
                self.assertFalse(row["complete"])
                approve.assert_not_called()

    def test_unresolved_even_with_geometry(self):
        single = inventory(self.r1, "pavilion", "r1", "manual", "version", [2])
        with patch.object(metrics, "review") as approve:
            row = metrics.score(self.r1, single, gold()[1:2], pages=[2])
            approve.assert_not_called()
        self.assertFalse(row["complete"])
        self.assertEqual((row["unresolved"], row["fallbacks"]), (1, 1))
        self.assertEqual(row["unresolved_reasons"], {"missing_predecessor": 1})
        self.assertEqual(row["fallback_reasons"], {"missing_predecessor": 1})

    def test_cli_rejects_bad_continuation_and_missing_revision_page(self):
        original = inventory(self.r1, "pavilion", "r1", "manual", "version")
        subset = inventory(self.r2, "pavilion", "r2", "manual", "version", list(range(2, 11)))
        changed = deepcopy(original)
        edge, = [e for e in changed["relations"] if e["kind"] == "continues"]
        edge["target"] = edge["source"]
        for r1, r2, expected in ((original, self.full, 0), (changed, self.full, 1),
                                 (original, subset, 1)):
            with self.subTest(broken=r1 is changed, incomplete=r2 is subset), \
                    patch.object(metrics, "inventory", side_effect=[r1, r2]):
                report, code = cli._comparison(Namespace(command="synthetic"))
                self.assertEqual(code, expected)
                self.assertEqual(report["complete"], code == 0)
                row = report["editions"]["r2"]
                self.assertEqual(row["expected_pages"], 10)
                self.assertEqual(row["coverage_complete"], r2 is self.full)
                self.assertEqual(row["processed_empty"], int(r2 is self.full))


class FractionalFrames(TestCase):
    def test_every_quarter_turn(self):
        # Nominal 2x half-pixel edges, then a rounded-up 603 x 403 device.
        for crop, box, rects in (
                ((0, 25, 300, 225), [45.25, 45.25, 145.25, 145.25],
                 [(91, 160, 291, 360), (41, 91, 241, 291),
                  (310, 41, 510, 241), (160, 310, 360, 510)]),
                ((10, 20, 311.125, 221.125), [211, 170, 291, 211],
                 [(403, 20, 563, 102), (301, 403, 383, 563),
                  (40, 301, 200, 383), (20, 40, 102, 200)])):
            with closing(pdfium.PdfDocument.new()) as pdf, closing(pdf.new_page(400, 300)) as page:
                page.set_cropbox(*crop)
                for rotation, expected in zip(range(0, 360, 90), rects, strict=True):
                    with self.subTest(crop=crop, rotation=rotation):
                        page.set_rotation(rotation)
                        self.assertEqual(metrics._truth_rect(page, box), expected)
