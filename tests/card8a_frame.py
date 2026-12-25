"""R62. Render each requested page once. Verify the full PNG against the
manifest before cropping. An approved crop must use that exact frame.
A digest mismatch must return no pixels and must never trigger a retry.
"""
from hashlib import sha256
from io import BytesIO
import unittest
from unittest.mock import patch

from PIL import Image
import pypdfium2 as pdfium

from neat.core import canonical
from tests.card8a_fixture import fixture
from tools.assets8a import preview
from tools.assets8a.inventory import inventory


class VerifiedFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = fixture()
        cls.doc = inventory(cls.raw, "atelier", "r1", "manual", "one", pages=[1])
        cls.pin = sha256(canonical(cls.doc)).hexdigest()
        item, = cls.doc["assets"]
        cls.key = item["id"]
        cls.approved = preview.review(cls.doc, cls.pin, [cls.key])

    def test_region_uses_the_only_rendered_frame(self):
        frames = []
        original = pdfium.PdfPage.render

        def capture(page, *args, **kwargs):
            bitmap = original(page, *args, **kwargs)
            with bitmap.to_pil() as source, source.convert("RGB") as image:
                buf = BytesIO()
                image.save(buf, format="PNG")
                frames.append(buf.getvalue())
            return bitmap

        with patch.object(pdfium.PdfPage, "render", capture):
            result = preview.preview(self.raw, self.doc, self.pin, self.key, self.approved)
        self.assertEqual(len(frames), 1)
        self.assertEqual(sha256(frames[0]).hexdigest(), self.doc["pages"][0]["png_sha256"])
        self.assertEqual(result.mode, "region")
        with Image.open(BytesIO(frames[0])) as frame, Image.open(BytesIO(result.png)) as crop:
            with frame.crop(result.pixels) as expected:
                self.assertEqual(crop.size, expected.size)
                self.assertEqual(crop.tobytes(), expected.tobytes())

    def test_bad_frame_is_rejected_before_cropping(self):
        with patch.object(preview, "render", return_value=b"changed") as render, \
                patch.object(Image.Image, "crop", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                preview.preview(self.raw, self.doc, self.pin, self.key, self.approved)
        render.assert_called_once()
