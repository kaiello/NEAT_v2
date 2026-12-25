"""R01/R02/R08/R17. Native footer geometry through the local release and reader."""
from base64 import b64decode
from io import BytesIO
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .check import prepare_collection

prepare_collection()

from neat import core
from neat.local_client import ask, open_source
from . import __main__ as cli, pipeline as etl, registry, release


CAPTION = "Figure A6: Transfer dial."


def _sheet(quote, *numbers):
    from reportlab.pdfgen.canvas import Canvas

    stream = BytesIO()
    sheet = Canvas(stream, pagesize=(612, 792), invariant=1)
    sheet.drawString(60, 710, quote)
    for x, y, number in numbers:
        sheet.drawString(x, y, number)
    sheet.showPage()
    sheet.save()
    return stream.getvalue()


def _bundle(*numbers):
    caption = dict(key="A6", kind="figure", parts=[dict(index=0, quote=CAPTION)])
    quote = "relay: See A6."
    redirect = dict(key="relay", kind="definition", see="A6", parts=[dict(index=0, quote=quote)])
    return dict(guide=(_sheet(quote), [None], [redirect]),
                plates=(_sheet(CAPTION, *numbers), ["17"], [caption]))


class PrintedFolio(unittest.TestCase):
    def setUp(self):
        self.store = etl.Objects(self.enterContext(TemporaryDirectory()))
        self.rt = release.runtime(self.store)

    def test_footer_original_and_physical_page(self):
        docs = _bundle((546, 30, "17"))
        with patch.object(etl, "_fixture", return_value=docs):
            result = cli._ingest(self.store, "outer", "r1", 0, 1, False)
            reviewed = release.review(self.rt, "outer")
            self.assertEqual(result["sha256"], reviewed["sha256"])
            release.publish(self.rt, "outer", reviewed["sha256"], 0)
            self.assertEqual(release.review(self.rt, "outer", active=True)["reopened"], 2)
        index, _ = core.load(self.store, "bench", reviewed["build"])
        page, = index["pages"]["plates"]
        self.assertEqual(page["lines"], [CAPTION, "17"])
        self.assertEqual(page["footer"]["line"], 2)
        response = ask(self.rt, "relay", edition="r1", generation=1)
        self.assertEqual(response["status"], "verified")
        source, plate = response["evidence"]
        self.assertEqual(source["document"], "guide")
        self.assertEqual((plate["document"], plate["page"], plate["label"], plate["line"],
                          plate["quote"], plate["start"]), ("plates", 1, "17", 1, CAPTION, 0))
        link = plate["link"]
        self.assertTrue(link.endswith("#page=1"))
        self.assertEqual(b64decode(open_source(self.rt, link)["body"]), docs["plates"][0])
        self.assertEqual(b64decode(open_source(self.rt, link, "bytes=0-15")["body"]), docs["plates"][0][:16])
        self.assertEqual(open_source(self.rt, link, who="limited")["statusCode"], 404)

    def test_body_number_cannot_establish_label(self):
        with patch.object(etl, "_fixture", return_value=_bundle((310, 400, "17"))):
            with self.assertRaises(ValueError):
                cli._ingest(self.store, "body", "r1", 0, 1, False)
        self.assertIsNone(self.store.read("SEAL#body"))
        self.assertIsNone(self.store.read("HEAD#bench"))

    def test_same_digits_inside_body_text(self):
        from tests.card8a_layout import swatches
        from tools.assets8a.inventory import inventory

        doc = inventory(swatches(), "garden", "v1", "swatches", "one", [1])
        page, = registry.reader_pages(doc)
        core._check_pages([page], ["17"], footers=True)
        self.assertIn("Color register  17", page["lines"])
        self.assertEqual(page["lines"][page["footer"]["line"]-1], "17")
        x, _, _, top = page["footer"]["box"]
        self.assertGreater(x, 320)
        self.assertLess(top, 50)

    def test_reader_rejects_invalid_or_cited_footer(self):
        footer = dict(line=2, box=[546, 30, 559, 39], visible=[0, 0, 612, 792], rotation=0)
        page = dict(method="native", lines=[CAPTION, "17"], footer=footer)
        core._check_pages([page], ["17"], footers=True)
        wrong = [dict(page, footer=footer | change) for change in (
            dict(line=True), dict(line=1), dict(rotation=90), dict(rotation=False),
            dict(box=None), dict(box=[310, 30, 322, 39]), dict(box=[546, 410, 559, 419]),
            dict(visible=[0, 0, 550, 792]), dict(box=[546, 30, 559, float("nan")]))]
        wrong.extend([dict(page, method="ocr"), dict(page, lines=[CAPTION, "17", "17"]),
                      dict(page, lines=["Page 17", "17"]), dict(page, lines=[CAPTION, "18"]),
                      dict(method="native", lines=[CAPTION, "17"])])
        for changed in wrong:
            with self.subTest(page=changed), self.assertRaises(ValueError):
                core._check_pages([changed], ["17"], footers=True)
        with self.assertRaises(ValueError):
            core._check_pages([page], ["17"])
        with self.assertRaises(ValueError):
            core._support(dict(index=0, quote="17"), [page], ["17"], "a"*64, "plates")
