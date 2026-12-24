"""R61/R62/R67. Invisible PDF objects cannot borrow support from panels or text."""
from io import BytesIO
import unittest

from reportlab.pdfgen.canvas import Canvas

from tests.card8a_occurrences import edges, observe, pin
from tests.card8a_portable import BytesStore
from tools.assets8a import portable
from tools.assets8a.preview import preview, review


def nested(kind, inset):
    out = BytesIO()
    pdf = Canvas(out, pagesize=(500, 500), invariant=1)
    pdf.setFillColor("white")
    pdf.rect(20, 95, 460, 335, fill=1, stroke=0)
    if inset:
        pdf.rect(25, 100, 450, 325, fill=1, stroke=0)
    for x, green in ((40, .2), (320, .7)):
        if kind == "Figure":
            pdf.setFillColorRGB(.8, green, .1)
            pdf.rect(x, 115, 140, 240, fill=1, stroke=0)
        else:
            pdf.grid([x, x+70, x+140], [115, 190, 275, 355])
    pdf.setFillColor("black")
    pdf.drawCentredString(250, 65, f"{kind} H1: Grids.")
    pdf.showPage()
    pdf.save()
    return out.getvalue()


def borrowed(covered, *, visible=False):
    out = BytesIO()
    pdf = Canvas(out, pagesize=(500, 500), invariant=1)
    rect = (100, 110, 220, 100)
    if covered:
        for color in ("red", "white"):
            pdf.setFillColor(color)
            pdf.rect(*rect, fill=1, stroke=0)
    pdf.setFillColor("black")
    if visible:
        pdf.rect(*rect)
        pdf.line(100, 110, 320, 210)
    pdf.drawString(110, 160, "Text only")
    pdf.drawString(100, 85, "Figure A1: Main.")
    pdf.showPage()
    pdf.rect(*rect)
    pdf.line(100, 110, 320, 210)
    pdf.drawString(100, 85, "Figure A1 (continued): Detail.")
    pdf.showPage()
    pdf.save()
    return out.getvalue()


class Support(unittest.TestCase):
    def round_trip(self, raw, count):
        plan = dict(page_count=count, pages=list(range(1, count+1)))
        doc = observe(raw)
        store = BytesStore()
        source = store.put("sources/studio/r1/book.pdf", raw)
        ptr = portable.export(store, doc, source, plan=plan)
        got = portable.load(store, ptr, scope="studio", original=source, plan=plan)
        self.assertEqual(got["assets"], doc["assets"])
        self.assertEqual(got["relations"], doc["relations"])
        return got

    def page_only(self, raw, doc, item):
        key, digest = item["id"], pin(doc)
        result = preview(raw, doc, digest, key)
        self.assertEqual((result.mode, result.sha256),
                         ("page", doc["pages"][item["page"]-1]["png_sha256"]))
        with self.subTest(page=item["page"], gate="status"):
            self.assertEqual(item["status"], "unresolved")
        with self.subTest(page=item["page"], gate="review"), self.assertRaises(ValueError):
            review(doc, digest, [key])
        return result.png

    def test_nested_background_cannot_resolve_competing_bodies(self):
        for kind in ("Figure", "Table"):
            frames = []
            for inset in (False, True):
                with self.subTest(kind=kind, inset=inset):
                    raw = nested(kind, inset)
                    doc = self.round_trip(raw, 1)
                    item, = doc["assets"]
                    self.assertEqual((item["kind"], item["name"]), (kind.lower(), "H1"))
                    frames.append(self.page_only(raw, doc, item))
                    self.assertEqual(edges(doc), [])
            self.assertEqual(frames[0], frames[1])

    def test_native_text_cannot_resurrect_a_covered_predecessor(self):
        frames = []
        for covered in (False, True):
            with self.subTest(covered=covered):
                raw = borrowed(covered)
                doc = self.round_trip(raw, 2)
                first, second = doc["assets"]
                self.assertTrue(second["continued"] and second["box"])
                frames.append([self.page_only(raw, doc, item) for item in (first, second)])
                self.assertEqual(edges(doc), [])
        self.assertEqual(frames[0], frames[1])

    def test_visible_linework_supports_the_exact_pair(self):
        raw = borrowed(False, visible=True)
        doc = self.round_trip(raw, 2)
        first, second = doc["assets"]
        self.assertEqual(edges(doc), [(second["id"], first["id"])])
        approved = review(doc, pin(doc), [first["id"], second["id"]])
        for item in (first, second):
            result = preview(raw, doc, pin(doc), item["id"], approved)
            self.assertEqual((result.mode, result.page), ("region", item["page"]))

    def test_repinned_claim_still_needs_original_pixel_support(self):
        from tests.card8a_registry_review import reidentify

        for label, raw in (("text", borrowed(True)), ("figure", nested("Figure", True)),
                           ("table", nested("Table", True))):
            with self.subTest(label=label):
                doc = observe(raw, [1])
                item, = doc["assets"]
                shape = doc["pages"][0]["placements"][0]
                item.update(reason="unique", status="candidate", placement=0, box=shape["box"])
                reidentify(doc, item)
                digest = pin(doc)
                decision = review(doc, digest, [item["id"]])
                view = preview(raw, doc, digest, item["id"], decision)
                self.assertEqual((view.mode, view.sha256), ("page", doc["pages"][0]["png_sha256"]))

    def test_one_disconnected_drawing_deliberately_falls_back(self):
        # One path with two separate posts has no continuous projection. The page is useful.
        out = BytesIO()
        pdf = Canvas(out, pagesize=(500, 500), invariant=1)
        path = pdf.beginPath()
        for x in (100, 280):
            path.rect(x, 110, 40, 100)
        pdf.drawPath(path, fill=1, stroke=0)
        pdf.drawString(100, 85, "Figure F1: Paired posts.")
        pdf.showPage()
        pdf.save()
        raw = out.getvalue()
        doc = self.round_trip(raw, 1)
        item, = doc["assets"]
        self.assertEqual(item["name"], "F1")
        self.page_only(raw, doc, item)

    def test_single_letter_spanning_the_rectangle_is_still_text(self):
        # A capital H covers every row and column of the white rectangle.
        out = BytesIO()
        pdf = Canvas(out, pagesize=(500, 500), invariant=1)
        pdf.setFillColor("white")
        pdf.rect(106, 110, 55, 71, fill=1, stroke=0)
        pdf.setFillColor("black")
        pdf.setFont("Helvetica", 100)
        pdf.drawString(97, 110, "H")
        pdf.setFont("Helvetica", 12)
        pdf.drawString(100, 85, "Figure H1: Glyph.")
        pdf.showPage()
        pdf.save()
        raw = out.getvalue()
        doc = self.round_trip(raw, 1)
        item, = doc["assets"]
        self.page_only(raw, doc, item)

    def test_members_outside_a_repinned_region_cannot_supply_ink(self):
        from tests.card8a_registry_review import reidentify

        out = BytesIO()
        pdf = Canvas(out, pagesize=(500, 500), invariant=1)
        for x in (20, 90, 160):
            pdf.rect(x, 410, 40, 40, fill=1, stroke=0)
        pdf.setFillColor("white")
        pdf.rect(100, 110, 220, 100, fill=1, stroke=0)
        pdf.setFillColor("black")
        pdf.drawString(110, 160, "Text only")
        pdf.drawString(100, 85, "Figure A1: Main.")
        pdf.showPage()
        pdf.save()
        raw = out.getvalue()
        doc = observe(raw)
        item, = doc["assets"]
        self.assertEqual(item["status"], "unresolved")
        shape = doc["pages"][0]["placements"][3]
        shape.pop("components")
        shape.update(kind="foreground", carrier=0, members=[1, 2])
        item.update(reason="unique", status="candidate", placement=3, box=shape["box"])
        reidentify(doc, item)
        digest = pin(doc)
        decision = review(doc, digest, [item["id"]])
        view = preview(raw, doc, digest, item["id"], decision)
        self.assertEqual((view.mode, view.sha256), ("page", doc["pages"][0]["png_sha256"]))

    def test_reviewed_split_band_with_an_interior_gap_stays_on_page(self):
        out = BytesIO()
        pdf = Canvas(out, pagesize=(400, 500), invariant=1)
        for rect in ((35, 196, 330, 230), (120, 187, 160, 6), (64, 123, 105, 60), (221, 123, 105, 60)):
            pdf.rect(*rect, fill=1, stroke=0)
        pdf.drawCentredString(200, 84, "Figure M45: Diptych.")
        pdf.showPage()
        pdf.save()
        raw = out.getvalue()
        doc = self.round_trip(raw, 1)
        item, = doc["assets"]
        digest = pin(doc)
        decision = review(doc, digest, [item["id"]])
        view = preview(raw, doc, digest, item["id"], decision)
        self.assertEqual((view.mode, view.sha256), ("page", doc["pages"][0]["png_sha256"]))
