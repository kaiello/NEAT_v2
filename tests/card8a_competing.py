"""R61–R62. One caption cannot authorize two separated, substantial vector
bodies, even when a shared background groups them. Reject review and keep
the full page. Split repeated OCR caption starts on a clearly separated
baseline only. Withhold location when the gap is uncertain.
Reused raster placements must stay distinct at each viewer rotation.
"""
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import unittest
from unittest.mock import patch

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from neat.core import canonical
from tests.card8a_fixture import fixture
from tools.assets8a.geometry import pixels
from tools.assets8a.inventory import inventory
from tools.assets8a.layout import ocr_lines
from tools.assets8a.preview import preview, review


def plates(background, fragments=False):
    stream = BytesIO()
    sheet = Canvas(stream, pagesize=(500, 500), invariant=1)
    if background:
        sheet.setFillColorRGB(*background)
        sheet.rect(20, 95, 460, 335, fill=1, stroke=0)
    if fragments:
        sheet.setFillColorRGB(.4, .5, .6)
        sheet.rect(40, 255, 420, 160, fill=1, stroke=0)
    for x, color in ((35, (.2, .3, .7)), (270, (.7, .3, .2))):
        sheet.setFillColorRGB(*color)
        sheet.rect(x, 110, 195, 140 if fragments else 295, fill=1, stroke=0)
    sheet.drawCentredString(250, 65, "Figure K7: Garden elevations.")
    sheet.showPage()
    sheet.save()
    return stream.getvalue()


def rotated_bays():
    # No native text. The two placements reuse one image and share a caption strip.
    tile = Image.new("RGB", (600, 900), (201, 211, 222))
    ImageDraw.Draw(tile).rectangle((40, 50, 560, 850), outline=(30, 30, 30), width=16)
    strip = Image.new("RGB", (2000, 128), "white")
    for x, text in ((530, "Figure B2: Arcade bay."), (1470, "Figure B3: Garden bay.")):
        ImageDraw.Draw(strip).text((x, 64), text, fill="black",
                                   font=ImageFont.load_default(size=52), anchor="mm")
    body, captions = ImageReader(tile), ImageReader(strip)
    stream = BytesIO()
    sheet = Canvas(stream, pagesize=(500, 500), invariant=1)
    for angle, matrix in ((0, (1, 0, 0, 1, 0, 0)), (90, (0, 1, -1, 0, 500, 0)),
                          (180, (-1, 0, 0, -1, 500, 500)), (270, (0, -1, 1, 0, 0, 500))):
        sheet.setPageRotation(angle)
        sheet.transform(*matrix)
        for x in (35, 270):
            sheet.drawImage(body, x, 110, 195, 295)
        sheet.drawImage(captions, 0, 55, 500, 32)
        sheet.showPage()
    sheet.save()
    return stream.getvalue()


class Competing(unittest.TestCase):
    def test_large_bodies_do_not_become_one_reviewable_plate(self):
        for background in (None, (1, 1, 1), (.8, .9, .9)):
            for fragments in (False, True):
                with self.subTest(background=background, fragments=fragments):
                    raw = plates(background, fragments)
                    doc = inventory(raw, "garden", "r1", "plates", "one")
                    item, = doc["assets"]
                    self.assertEqual(item["status"], "unresolved")
                    self.assertIsNone(item["box"])
                    pin = sha256(canonical(doc)).hexdigest()
                    with self.assertRaises(ValueError):
                        review(doc, pin, [item["id"]])
                    result = preview(raw, doc, pin, item["id"])
                    self.assertEqual(result.mode, "page")
                    self.assertEqual(result.sha256, doc["pages"][0]["png_sha256"])

    def test_same_baseline_ocr_needs_a_clear_column_gap(self):
        # Controlled Tesseract word positions over the two original bay captions.
        with closing(pdfium.PdfDocument(fixture())) as pdf, closing(pdf[2]) as page:
            for gap in (240, 8):
                with self.subTest(gap=gap):
                    words = "Figure B2: Arcade bay. Figure B3: Garden bay.".split()
                    rows = ["header"]
                    x = 230
                    for i, word in enumerate(words):
                        if i == 4:
                            x += gap - 12
                        width = len(word) * 22
                        rows.append(f"5\t1\t1\t1\t1\t{i+1}\t{x}\t1060\t{width}\t44\t99\t{word}")
                        x += width + 12
                    with patch("tools.assets8a.layout.subprocess.run") as tesseract:
                        tesseract.return_value.stdout = "\n".join(rows).encode()
                        lines = ocr_lines(page)
                    self.assertEqual(" ".join(line["text"] for line in lines), " ".join(words))
                    if gap == 240:
                        self.assertEqual([line["text"] for line in lines],
                                         ["Figure B2: Arcade bay.", "Figure B3: Garden bay."])
                        self.assertLess(lines[0]["box"][2], 240)
                        self.assertGreater(lines[1]["box"][0], 240)
                    else:
                        self.assertTrue(all(line["box"] is None for line in lines))

    def test_rotated_ocr_never_joins_or_swaps_reused_placements(self):
        raw = rotated_bays()
        doc = inventory(raw, "garden", "r1", "bays", "one")
        pin = sha256(canonical(doc)).hexdigest()
        targets = {"B2": [70, 190, 460, 780], "B3": [540, 190, 930, 780]}
        pairs = 0
        with closing(pdfium.PdfDocument(raw)) as pdf:
            for angle, row in zip((0, 90, 180, 270), doc["pages"], strict=True):
                with self.subTest(angle=angle), closing(pdf[row["index"]]) as page:
                    self.assertEqual((row["geometry"]["rotation"], row["method"]), (angle, "ocr"))
                    items = [a for a in doc["assets"] if a["page"] == row["page"]]
                    self.assertTrue(items)
                    located = set()
                    for item in items:
                        if item["status"] == "unresolved":
                            with self.assertRaises(ValueError):
                                review(doc, pin, [item["id"]])
                            self.assertEqual(preview(raw, doc, pin, item["id"]).mode, "page")
                            continue
                        # Check physical sides and IDs independently of title spelling.
                        name = item["name"]
                        self.assertIn(name, targets)
                        self.assertNotIn(name, located)
                        located.add(name)
                        self.assertEqual(list(pixels(page, item["box"])), targets[name])
                        l, _, r, _ = pixels(page, item["caption_box"])
                        self.assertTrue(r < 500 if name == "B2" else l > 500)
                    pairs += located == set(targets)
        self.assertGreater(pairs, 0)

    def test_dominant_outline_with_interior_details_and_subordinate_blocks(self):
        for outline, large in ((False, False), (True, True), (True, False)):
            with self.subTest(outline=outline, large=large):
                stream = BytesIO()
                sheet = Canvas(stream, pagesize=(500, 500), invariant=1)
                sheet.setFillColorRGB(.8, .9, .9)
                if outline:
                    sheet.ellipse(50, 170, 450, 430, fill=1, stroke=1)
                else:
                    sheet.rect(50, 170, 400, 260, fill=1, stroke=1)
                sheet.setFillColorRGB(.3, .4, .5)
                for x in (98, 310):
                    sheet.rect(x, 127, 90, 39, fill=1, stroke=0)
                if large:
                    for x in (68, 270):
                        sheet.rect(x, 215, 162, 170, fill=1, stroke=0)
                else:
                    for x in (110, 215, 320):
                        sheet.rect(x, 245, 70, 110, fill=1, stroke=0)
                sheet.drawCentredString(250, 96, "Figure C2: Dial.")
                sheet.showPage()
                sheet.save()
                doc = inventory(stream.getvalue(), "garden", "r1", "dial", "one")
                item, = doc["assets"]
                if outline and not large:
                    self.assertEqual(item["status"], "candidate")
                    self.assertEqual(len(doc["pages"][0]["placements"][item["placement"]]["members"]), 2)
                else:
                    self.assertEqual(item["status"], "unresolved")
                    with self.assertRaises(ValueError):
                        review(doc, sha256(canonical(doc)).hexdigest(), [item["id"]])
