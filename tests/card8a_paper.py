"""R61/R62/R67. Matching paper and native text cannot support a plate."""
from io import BytesIO
import unittest

from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from tests.card8a_occurrences import edges, observe, pin
from tests.card8a_portable import BytesStore
from tests.card8a_registry_review import reidentify
from tools.assets8a import portable
from tools.assets8a.preview import preview, review


GRAY = (245, 245, 245)
RED = (255, 0, 0)
DARK = (22, 37, 61)


def paper(rgb, covered, *, text=True, visible=False, mixed=False, swatch=None):
    out = BytesIO()
    pdf = Canvas(out, pagesize=(500, 500), invariant=1)
    pdf.drawImage(ImageReader(Image.new("RGB", (500, 500), rgb)), 0, 0, 500, 500)
    if mixed:
        pdf.setFillColor("black")
        pdf.rect(0, 422, 20, 10, fill=1, stroke=0)
    rect = (100, 110, 220, 100)
    if covered:
        pdf.setFillColor("blue")
        pdf.rect(*rect, fill=1, stroke=0)
        pdf.setFillColorRGB(*(v/255 for v in rgb))
        pdf.rect(*rect, fill=1, stroke=0)
    if swatch is not None:
        pdf.setFillColorRGB(*(v/255 for v in swatch))
        pdf.rect(*rect, fill=1, stroke=0)
    if visible:
        pdf.setStrokeColor("white" if max(rgb) < 128 else "black")
        pdf.setLineWidth(.5)
        pdf.rect(*rect)
        pdf.line(100, 110, 320, 210)
    pdf.setFillColor("black")
    if text:
        pdf.drawString(110, 160, "Text only")
    pdf.drawString(100, 85, "Figure A1: Main.")
    pdf.showPage()
    pdf.rect(*rect)
    pdf.line(100, 110, 320, 210)
    pdf.drawString(100, 85, "Figure A1 (continued): Detail.")
    pdf.showPage()
    pdf.save()
    return out.getvalue()


class Paper(unittest.TestCase):
    def round_trip(self, raw):
        plan = dict(page_count=2, pages=[1, 2])
        doc = observe(raw)
        store = BytesStore()
        src = store.put("sources/studio/r1/book.pdf", raw)
        ptr = portable.export(store, doc, src, plan=plan)
        loaded = portable.load(store, ptr, scope="studio", original=src, plan=plan)
        self.assertEqual(loaded["assets"], doc["assets"])
        self.assertEqual(loaded["relations"], doc["relations"])
        return loaded

    def withheld(self, raw):
        doc = self.round_trip(raw)
        first, second = doc["assets"]
        self.assertTrue(second["continued"] and second["box"])
        digest = pin(doc)
        for item, page in zip((first, second), doc["pages"], strict=True):
            key = item["id"]
            view = preview(raw, doc, digest, key)
            self.assertEqual((view.mode, view.sha256), ("page", page["png_sha256"]))
            with self.subTest(page=item["page"], gate="review"), self.assertRaises(ValueError):
                review(doc, digest, [key])
        with self.subTest(gate="edges"):
            self.assertEqual(edges(doc), [])
        with self.subTest(gate="status"):
            self.assertEqual((first["status"], second["reason"]), ("unresolved", "missing_predecessor"))
        return preview(raw, doc, digest, first["id"]).png

    def test_same_frame_no_predecessor_across_paper_colors(self):
        for rgb in (GRAY, RED, DARK, (255, 255, 255), (248, 248, 248), (247, 247, 247), (120, 171, 72)):
            with self.subTest(rgb=rgb):
                plain = self.withheld(paper(rgb, False))
                self.assertEqual(self.withheld(paper(rgb, True)), plain)

    def test_covered_fill_without_text(self):
        self.withheld(paper(GRAY, True, text=False))

    def test_repinned_text_only_box_still_opens_as_page(self):
        for rgb in (GRAY, RED, DARK):
            with self.subTest(rgb=rgb):
                raw = paper(rgb, True)
                doc = observe(raw, [1])
                item, = doc["assets"]
                placements = doc["pages"][0]["placements"]
                i, = [i for i, shape in enumerate(placements) if shape["box"] == [100, 110, 320, 210]]
                item.update(reason="unique", status="candidate", placement=i, box=placements[i]["box"])
                reidentify(doc, item)
                digest = pin(doc)
                decision = review(doc, digest, [item["id"]])
                view = preview(raw, doc, digest, item["id"], decision)
                self.assertEqual((view.mode, view.sha256), ("page", doc["pages"][0]["png_sha256"]))

    def test_visible_linework_on_light_and_dark_paper(self):
        for rgb in (GRAY, DARK):
            with self.subTest(rgb=rgb):
                raw = paper(rgb, True, visible=True)
                doc = self.round_trip(raw)
                first, second = doc["assets"]
                self.assertEqual(edges(doc), [(second["id"], first["id"])])
                digest = pin(doc)
                approved = review(doc, digest, [first["id"], second["id"]])
                for item in (first, second):
                    view = preview(raw, doc, digest, item["id"], approved)
                    self.assertEqual((view.mode, view.page), ("region", item["page"]))

    def test_mixed_page_border_withholds_even_a_real_drawing(self):
        self.withheld(paper(GRAY, True, visible=True, mixed=True))

    def test_subthreshold_fill_is_not_independent_graphic_support(self):
        self.withheld(paper(GRAY, False, swatch=(241, 241, 241)))

    def test_lettering_does_not_turn_a_uniform_swatch_into_detail(self):
        raw = paper(GRAY, False, swatch=RED)
        doc = self.round_trip(raw)
        first, second = doc["assets"]
        self.assertEqual(edges(doc), [(second["id"], first["id"])])
        digest = pin(doc)
        decision = review(doc, digest, [first["id"]])
        result = preview(raw, doc, digest, first["id"], decision)
        self.assertEqual((result.mode, result.sha256), ("page", doc["pages"][0]["png_sha256"]))
