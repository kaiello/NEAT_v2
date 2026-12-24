"""R61–R62. One caption cannot authorize two separated, substantial vector
bodies, even when a shared background groups them. Reject review and keep
the full page. Split repeated OCR caption starts on a clearly separated
baseline only. Withhold location when the gap is uncertain.
"""
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import unittest
from unittest.mock import patch

import pypdfium2 as pdfium
from reportlab.pdfgen.canvas import Canvas

from neat.core import canonical
from tests.card8a_fixture import fixture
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
