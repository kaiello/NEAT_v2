"""R12, R38–R41. Offline English query and whole-page candidates only."""
from contextlib import closing
from hashlib import sha256
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import visual


class VisualCandidates(unittest.TestCase):
    def test_missing_and_wrong_pins(self):
        with patch.dict(os.environ, NEAT_CLIP_DIR=""):
            with self.assertRaises(ValueError):
                visual.Visual()
        with TemporaryDirectory() as folder, patch.dict(os.environ, NEAT_CLIP_DIR=folder):
            with self.assertRaises(ValueError):
                visual.Visual()
            for name in visual.FILES:
                Path(folder, name).write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                visual.Visual()

    def test_unexpected_files_and_links(self):
        pins = {"config.json": sha256(b"{}").hexdigest()}
        with TemporaryDirectory() as root, patch.dict(visual.FILES, pins, clear=True):
            folder = Path(root, "model")
            folder.mkdir()
            path = folder / "config.json"
            path.write_bytes(b"{}")
            extra = folder / "unlisted"
            extra.write_bytes(b"{}")
            with patch.dict(os.environ, NEAT_CLIP_DIR=str(folder)):
                with self.assertRaises(ValueError):
                    visual.Visual()
                extra.rename(target := Path(root, "outside"))
                path.unlink()
                path.symlink_to(target)
                with self.assertRaises(ValueError):
                    visual.Visual()

    @unittest.skipUnless(os.environ.get("NEAT_CLIP_TEST") == "1", "local pinned CLIP required")
    def test_real_pair(self):
        import pypdfium2 as pdfium
        from neat import bench
        from tools.assets8a.geometry import render

        model = visual.Visual()
        raw = bench.sample("r1")["atlas"][0]
        with closing(pdfium.PdfDocument(raw)) as doc, closing(doc[0]) as page:
            pixels = render(page)
        query, image = model.query("Closed latch"), model.page(pixels)
        for vector in (query, image):
            self.assertIs(type(vector), list)
            self.assertEqual(len(vector), 512)
            self.assertTrue(all(type(x) is float and math.isfinite(x) for x in vector))
            self.assertAlmostEqual(math.hypot(*vector), 1.0, places=5)
        self.assertNotEqual(query, image)
        self.assertEqual(image, model.page(pixels))
        for text in (" ", "latch " * 80):
            with self.assertRaises(ValueError):
                model.query(text)
