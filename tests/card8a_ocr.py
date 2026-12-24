"""R64 contract probes. Run the real optional OCRmyPDF lane separately by CLI."""
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from neat.core import canonical, decode
from tests.card8a_fixture import fixture
from tools.assets8a import ocr


class Correspondence(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = fixture()
        # A harmless PDF comment after the header makes a distinct byte pin.
        cls.copy = cls.raw.replace(b"ReportLab", b"ReportLAb", 1)
        if cls.raw == cls.copy:
            raise ValueError("fixture lacks expected producer tag")
        cls.record = ocr.mapping(cls.raw, cls.copy)

    def test_map_is_private_candidate_evidence(self):
        doc = decode(self.record)
        self.assertIs(doc["authoritative"], False)
        self.assertEqual(doc["original_sha256"], sha256(self.raw).hexdigest())
        self.assertEqual(doc["derivative_sha256"], sha256(self.copy).hexdigest())
        self.assertEqual(doc["page_count"], 9)
        self.assertEqual(len(doc["pages"]), 9)
        for i, row in enumerate(doc["pages"]):
            self.assertEqual((row["original"], row["derivative"], row["viewer"]), (i, i, i+1))
            self.assertEqual(len(row["rgb_sha256"]), 64)
        rotated = doc["pages"][6]
        self.assertEqual(rotated["media"], [0, 0, 440, 540])
        self.assertEqual(rotated["crop"], [20, 30, 420, 510])
        self.assertEqual(rotated["rotation"], 90)
        self.assertNotIn(b"Page L-", self.record)

    def test_changed_bytes_shifted_pages_and_forged_map(self):
        for a, b in ((self.copy, self.copy), (self.raw, self.raw), (fixture("r2"), self.copy)):
            with self.subTest(case=len(a)), self.assertRaises(ValueError):
                ocr.verify(a, b, self.record)
        for field, value in (("original", 1), ("derivative", True), ("viewer", 9),
                             ("rotation", 90), ("extra", 0)):
            doc = decode(self.record)
            doc["pages"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                ocr.verify(self.raw, self.copy, canonical(doc))

    def test_changed_geometry_and_equal_size_page_swap(self):
        rows = decode(self.record)["pages"]
        for field in ("media", "crop", "rotation", "rgb_sha256"):
            other = [dict(row) for row in rows]
            other[0][field] = other[6][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                ocr.check_pages(rows, other)
        for other in (rows[:-1], [rows[1], rows[0], *rows[2:]], []):
            with self.assertRaises(ValueError):
                ocr.check_pages(rows, other)

    def test_altered_pdf_bytes_fail_correspondence(self):
        import pypdfium2 as pdfium

        for change in ("control", "swap", "rotate", "crop", "media"):
            with self.subTest(change=change), closing(pdfium.PdfDocument(self.raw)) as source, \
                    closing(pdfium.PdfDocument.new()) as other:
                order = [1, 0, *range(2, 9)] if change == "swap" else list(range(9))
                other.import_pages(source, order)
                with closing(other[6]) as page:
                    if change == "rotate":
                        page.set_rotation(0)
                    elif change == "crop":
                        page.set_cropbox(21, 31, 420, 510)
                    elif change == "media":
                        page.set_mediabox(0, 0, 441, 540)
                stream = BytesIO()
                other.save(stream)
                if change == "control":
                    ocr.mapping(self.raw, stream.getvalue())
                else:
                    with self.assertRaises(ValueError):
                        ocr.mapping(self.raw, stream.getvalue())


class Comparison(TestCase):
    def test_phrase_membership_is_exact_and_physical(self):
        texts = [f"Page L-{n}" for n in range(1, 10)]
        texts[4] += " MAPLE\nCANOPY"
        texts[5] += " CEDAR LINTELS"
        texts[8] += " stone arch"
        self.assertEqual(ocr.measure(texts), {"labels": 9, "scan": 1, "mixed": 0, "stamp": 0})
        texts[0] += " MAPLE CANOPY STONE ARCH Page L-3"
        self.assertEqual(ocr.measure(texts), {"labels": 8, "scan": 0, "mixed": 0, "stamp": 0})
        with self.assertRaises(ValueError):
            ocr.measure(texts[:-1])

    def test_real_baseline_and_no_private_output(self):
        with TemporaryDirectory() as folder:
            code, report = ocr.run(Path(folder), baseline_only=True)
            self.assertEqual(code, 0)
            self.assertEqual(report["baseline"], {"labels": 9, "scan": 1, "mixed": 0, "stamp": 1})
            self.assertEqual(report["ocr_pages"], 2)
            self.assertNotIn("derivative", report)
            self.assertEqual(list(Path(folder).iterdir()), [])
            for value in (folder, "LINTEL", "Page L-", "ARCH", "PAVILION"):
                self.assertNotIn(value.encode(), canonical(report))

    def test_no_silent_fallback(self):
        with TemporaryDirectory() as folder, patch.object(ocr, "derive", side_effect=OSError):
            code, report = ocr.run(Path(folder))
            self.assertEqual(code, 2)
            self.assertIn("baseline", report)
            self.assertNotIn("derivative", report)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_reject_occupied_or_linked_folders(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "safe"
            target.mkdir(mode=0o700)
            link = root / "link"
            link.symlink_to(target, target_is_directory=True)
            for item in (root, link):
                with self.subTest(item=item.name):
                    self.assertEqual(ocr.run(item)[0], 2)
            self.assertEqual(list(target.iterdir()), [])
