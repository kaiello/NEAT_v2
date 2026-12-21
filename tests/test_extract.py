"""R01/R02 extraction checks. All pages are original, in-memory fixtures."""
from contextlib import closing
from io import BytesIO
import os
import subprocess
import unittest
from unittest.mock import patch

import pypdfium2 as pdfium
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from neat import relay
from neat.extract import _english_data, extract


def document(*pages):
    stream = BytesIO()
    canvas = Canvas(stream, invariant=1)
    for width, height, content in pages:
        canvas.setPageSize((width, height))
        if isinstance(content, bytes):
            canvas.drawImage(ImageReader(BytesIO(content)), 0, 0, width, height)
        else:
            canvas.setFont("Helvetica", 20)
            for i, text in enumerate(content):
                canvas.drawString(24, height - 45 - 42 * i, text)
        canvas.showPage()
    canvas.save()
    return stream.getvalue()


def raster():
    # Flatten our own text into a bitmap. No external fonts or files.
    raw = document((360, 180, ["Orange marker", "Page 72"]))
    with closing(pdfium.PdfDocument(raw)) as doc:
        page = doc[0]
        bitmap = page.render(scale=4)
        try:
            out = BytesIO()
            bitmap.to_pil().save(out, format="PNG")
            return out.getvalue()
        finally:
            bitmap.close()
            page.close()


class PdfExtraction(unittest.TestCase):
    def test_stamped_scan_uses_real_ocr_and_keeps_marker_once(self):
        for edition, ordinal in (("r1", 4), ("r2", 5)):
            raw, labels, _ = relay.sample(edition)["diagrams"]
            self.assertEqual(labels[ordinal - 1], "9")
            with closing(pdfium.PdfDocument(raw)) as pdf, closing(pdf[ordinal - 1]) as leaf:
                with closing(leaf.get_textpage()) as text:
                    self.assertEqual(text.get_text_bounded().strip(), "Page 9")
            pages = extract(raw)
            self.assertTrue(all(p["method"] == "native" for p in pages[:-1]))
            self.assertEqual(pages[ordinal - 1], {
                "method": "ocr", "lines": ["Page 9", "Amber fault lamp means coil check is required."]})

    def test_stamp_cannot_conflict_disappear_or_duplicate(self):
        raw = document((360, 180, ["Page 9"]))
        with patch("neat.extract._ocr", return_value=["Body"]):
            self.assertEqual(extract(raw), [{"method": "ocr", "lines": ["Page 9", "Body"]}])
        for lines in ([], ["Page 9"], ["Page 8", "Body"], ["Page 9", "page 9", "Body"],
                      ["Page 9", "Body", "Page 9"]):
            with self.subTest(lines=lines), patch("neat.extract._ocr", return_value=lines):
                with self.assertRaises(ValueError):
                    extract(raw)
        for stamps in (["Page 9", "Page 9"], ["Page 9", "Page 8"]):
            with patch("neat.extract._ocr", return_value=["Page 9", "Body"]):
                with self.assertRaises(ValueError):
                    extract(document((360, 180, stamps)))

    def test_configured_weights_do_not_depend_on_path_lookup(self):
        folder = _english_data()
        with patch.dict(os.environ, {"TESSDATA_PREFIX": folder}), \
                patch("neat.extract.shutil.which", side_effect=AssertionError):
            self.assertEqual(_english_data(), folder)

    def test_mixed_methods_preserve_page_slots_and_printed_lines(self):
        raw = document((360, 180, ["First marker", "Page A-1"]),
                       (360, 180, raster()),
                       (360, 180, ["Final marker", "Page B-4"]))
        expected = [
            {"method": "native", "lines": ["First marker", "Page A-1"]},
            {"method": "ocr", "lines": ["Orange marker", "Page 72"]},
            {"method": "native", "lines": ["Final marker", "Page B-4"]},
        ]
        self.assertEqual(extract(raw), expected)
        self.assertEqual(extract(raw), expected)

    def test_mismatched_english_weights_are_rejected(self):
        raw = document((360, 180, raster()))
        with patch("neat.extract.ENG", "0" * 64), patch("subprocess.run") as run:
            with self.assertRaises(ValueError):
                extract(raw)
            run.assert_not_called()

    def test_native_text_does_not_invoke_ocr(self):
        raw = document((360, 180, ["Field guide", "Page 1"]))
        with patch("subprocess.run") as ocr:
            self.assertEqual(extract(raw), [{"method": "native", "lines": ["Field guide", "Page 1"]}])
            ocr.assert_not_called()

    def test_blank_or_failed_ocr_invalidates_the_whole_edition(self):
        raw = document((360, 180, ["Cover"]), (360, 180, []))
        with self.assertRaises(ValueError):
            extract(raw)
        for failure in (FileNotFoundError(), subprocess.TimeoutExpired("tesseract", 20)):
            with self.subTest(failure=type(failure)), patch("subprocess.run", side_effect=failure):
                with self.assertRaises(ValueError):
                    extract(raw)

    def test_disagreeing_page_counts_abort_before_ocr(self):
        raw = document((360, 180, ["Cover"]), (360, 180, ["Final marker"]))
        with patch("docling_parse.pdf_parser.DoclingPdfParser") as parser, \
                patch("subprocess.run") as ocr:
            native = parser.return_value.load.return_value
            native.number_of_pages.return_value = 1
            with self.assertRaises(ValueError):
                extract(raw)
            native.get_page.assert_not_called()
            native.unload.assert_called_once()
            ocr.assert_not_called()

    def test_preflight_rejects_invalid_inputs_before_ocr(self):
        page = (360, 180, [])
        invalid = [b"", "invalid", b"%PDF-1.7\n%%EOF", document(page)[:-15],
                   document(*([page] * 17)), document(page, (4000, 1200, [])),
                   b"%PDF-" + bytes(3 * 1024 * 1024) + b"%%EOF"]
        with patch("subprocess.run") as ocr:
            for number, raw in enumerate(invalid):
                with self.subTest(number=number), self.assertRaises(ValueError):
                    extract(raw)
            ocr.assert_not_called()
