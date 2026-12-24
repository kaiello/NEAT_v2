"""R61/R62/R67. Visibility comes from the original frame, including overpaint."""
from io import BytesIO
import unittest

from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from tests.card8a_occurrences import edges, observe, pin
from tests.card8a_portable import BytesStore
from tools.assets8a import portable
from tools.assets8a.preview import Approval, preview, review


def carrier(kind, grids=False, decoration=False):
    out = BytesIO()
    pdf = Canvas(out, pagesize=(500, 500), invariant=1)
    pdf.setFillColorRGB(1, 1, 1)
    pdf.rect(20, 95, 460, 335, fill=1, stroke=0)
    if grids:
        for x in (35, 270):
            pdf.grid([x, x+97.5, x+195], [110, 200, 310, 405])
    else:
        for x, color in ((135, (.2, .3, .7)), (310, (.7, .3, .2))):
            pdf.setFillColorRGB(*color)
            pdf.rect(x, 110, 155, 295, fill=1, stroke=0)
        if decoration:
            pdf.setFillColorRGB(1, 1, 1)
            pdf.rect(22, 110, 100, 295, fill=1, stroke=0)
    pdf.setFillColorRGB(0, 0, 0)
    pdf.drawCentredString(250, 65, f"{kind} H1: Grids.")
    pdf.showPage()
    pdf.save()
    return out.getvalue()


def blank_first(kind=None, covered=False):
    out = BytesIO()
    pdf = Canvas(out, pagesize=(500, 500), invariant=1)
    rect = (100, 110, 220, 100)
    if kind == "vector":
        pdf.setFillColor("red" if covered else "white")
        pdf.rect(*rect, fill=1, stroke=0)
    if kind == "raster":
        tile = Image.new("RGB", (220, 100), "red" if covered else "white")
        pdf.drawImage(ImageReader(tile), *rect)
    if covered:
        pdf.setFillColor("white")
        pdf.rect(*rect, fill=1, stroke=0)
    pdf.setFillColor("black")
    pdf.drawString(100, 85, "Figure J1: Front.")
    pdf.showPage()
    pdf.setFillColor("red")
    pdf.rect(*rect, fill=1, stroke=1)
    pdf.setFillColor("black")
    pdf.drawString(100, 85, "Figure J1 (continued): Back.")
    pdf.showPage()
    pdf.save()
    return out.getvalue()


class Visibility(unittest.TestCase):
    def page_only(self, raw, m, item):
        key, digest = item["id"], pin(m)
        got = preview(raw, m, digest, key)
        self.assertEqual((got.mode, got.sha256), ("page", m["pages"][item["page"]-1]["png_sha256"]))
        with self.subTest(page=item["page"], gate="status"):
            self.assertEqual(item["status"], "unresolved")
        with self.subTest(page=item["page"], gate="review"), self.assertRaises(ValueError):
            review(m, digest, [key])
        with self.subTest(page=item["page"], gate="preview"), self.assertRaises(ValueError):
            preview(raw, m, digest, key, Approval(digest, (key,)))
        return got.png

    def test_shared_carrier_grid_veto_for_both_kinds(self):
        for kind in ("Figure", "Table"):
            with self.subTest(kind=kind):
                raw = carrier(kind, grids=True)
                doc = observe(raw)
                item, = doc["assets"]
                self.assertEqual(item["kind"], kind.lower())
                self.page_only(raw, doc, item)

    def test_invisible_extreme_cannot_mask_visible_competition(self):
        frames = []
        for decoration in (False, True):
            with self.subTest(decoration=decoration):
                raw = carrier("Figure", decoration=decoration)
                doc = observe(raw)
                item, = doc["assets"]
                frames.append(self.page_only(raw, doc, item))
        plain, decorated = frames
        self.assertEqual(plain, decorated)

    def test_blank_placements_cannot_supply_predecessors(self):
        plan = dict(page_count=2, pages=[1, 2])
        plain = blank_first()
        base = observe(plain)
        frame = self.page_only(plain, base, base["assets"][0])
        for kind in ("vector", "raster"):
            for covered in (False, True):
                with self.subTest(kind=kind, covered=covered):
                    raw = blank_first(kind, covered)
                    doc = observe(raw)
                    first, second = doc["assets"]
                    self.assertIn(kind, [p["kind"] for p in doc["pages"][0]["placements"]])
                    self.assertEqual(self.page_only(raw, doc, first), frame)
                    self.assertTrue(second["continued"] and second["box"])
                    self.page_only(raw, doc, second)
                    store = BytesStore()
                    ref = store.put("sources/studio/r1/book.pdf", raw)
                    ptr = portable.export(store, doc, ref, plan=plan)
                    loaded = portable.load(store, ptr, scope="studio", original=ref, plan=plan)
                    self.assertEqual(loaded["relations"], doc["relations"])
                    self.assertEqual(edges(loaded), [])

    def test_rehashed_approval_cannot_turn_white_pixels_into_a_region(self):
        from tests.card8a_registry_review import reidentify

        raw = blank_first("vector")
        doc = observe(raw, [1])
        first, = doc["assets"]
        shape, = doc["pages"][0]["placements"]
        first.update(placement=0, box=shape["box"], reason="unique", status="candidate")
        reidentify(doc, first)
        digest = pin(doc)
        approved = review(doc, digest, [first["id"]])
        result = preview(raw, doc, digest, first["id"], approved)
        self.assertEqual((result.mode, result.sha256), ("page", doc["pages"][0]["png_sha256"]))

    def test_same_color_backdrop_has_no_visible_plate_boundary(self):
        frames = []
        for draw in (False, True):
            out = BytesIO()
            pdf = Canvas(out, pagesize=(500, 500), invariant=1)
            pdf.drawImage(ImageReader(Image.new("RGB", (500, 500), "red")), 0, 0, 500, 500)
            if draw:
                pdf.setFillColor("red")
                pdf.rect(100, 110, 220, 100, fill=1, stroke=0)
            pdf.setFillColor("black")
            pdf.drawString(100, 85, "Figure J1: Front.")
            pdf.showPage()
            pdf.save()
            raw = out.getvalue()
            doc = observe(raw)
            frames.append(self.page_only(raw, doc, doc["assets"][0]))
        self.assertEqual(frames[0], frames[1])
