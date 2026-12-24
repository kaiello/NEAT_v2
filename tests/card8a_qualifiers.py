"""R61/R62/R67. Bind continuation edges to complete printed identifiers."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from reportlab.pdfgen.canvas import Canvas

from neat.core import canonical
from tests.card8a_occurrences import edges, observe, pin, sheets
from tests.card8a_portable import BytesStore
from tools.assets8a import portable
from tools.assets8a.contract import parse
from tools.assets8a.preview import preview, review


class Qualifiers(unittest.TestCase):
    def pair(self, first, second):
        raw = sheets(first, second)
        doc = observe(raw)
        store = BytesStore()
        ref = store.put("sources/studio/r1/book.pdf", raw)
        plan = dict(page_count=2, pages=[1, 2])
        ptr = portable.export(store, doc, ref, plan=plan)
        got = portable.load(store, ptr, scope="studio", original=ref, plan=plan)
        self.assertEqual(got["assets"], doc["assets"])
        self.assertEqual(got["relations"], doc["relations"])
        a, b = got["assets"]
        self.assertEqual([(x["page"], x["caption"]) for x in (a, b)], [(1, first), (2, second)])
        return raw, got, a, b

    def test_qualified_pair_and_isolated_continuation(self):
        raw, doc, a, b = self.pair("Figure B23(J)", "Figure B23(J) (continued)")
        self.assertEqual(edges(doc), [(b["id"], a["id"])])
        self.assertEqual([(x["name"], x["continued"]) for x in (a, b)],
                         [("B23(J)", False), ("B23(J)", True)])
        approved = review(doc, pin(doc), [b["id"]])
        # The two distinct solid swatches have visible boundaries on the page.
        # The qualified link is correct but the interior alone is uniform.
        self.assertEqual(preview(raw, doc, pin(doc), b["id"], approved).mode, "page")
        part = observe(raw, [2])
        item, = part["assets"]
        self.assertEqual((item["id"], item["reason"]), (b["id"], "missing_predecessor"))
        self.assertEqual(edges(part), [])
        with self.assertRaises(ValueError):
            review(part, pin(part), [item["id"]])

    def test_parent_cannot_continue_child(self):
        for child, parent, first, second in (
            ("B23(J)", "B23", "Figure B23(J)", "Figure B23 (continued): Main view."),
            ("2.1-A", "2.1", "Figure 2.1-A: Front.", "Figure 2.1 (continued): Rear."),
        ):
            with self.subTest(child=child):
                raw, doc, a, b = self.pair(first, second)
                self.assertEqual(edges(doc), [])
                self.assertEqual((a["name"], b["name"], b["reason"]),
                                 (child, parent, "missing_predecessor"))
                with self.assertRaises(ValueError):
                    review(doc, pin(doc), [b["id"]])
                self.assertEqual(preview(raw, doc, pin(doc), b["id"]).mode, "page")

    def test_qualified_pair_with_detail_reopens_a_region(self):
        stream = BytesIO()
        pdf = Canvas(stream, pagesize=(500, 500), invariant=1)
        for caption in ("Figure B23(J)", "Figure B23(J) (continued): Detail."):
            pdf.rect(100, 110, 220, 100)
            pdf.line(100, 110, 320, 210)
            pdf.drawString(100, 85, caption)
            pdf.showPage()
        pdf.save()
        raw = stream.getvalue()
        doc = observe(raw)
        a, b = doc["assets"]
        self.assertEqual(edges(doc), [(b["id"], a["id"])])
        approved = review(doc, pin(doc), [b["id"]])
        self.assertEqual(preview(raw, doc, pin(doc), b["id"], approved).mode, "region")

    def test_ambiguous_marker_is_never_an_ordinary_parent(self):
        for tail in (" continued — Main view.", " - continued, Main view.", " continued, Main view.",
                     " - A (continued)", " continued (continued)", ": (continued)"):
            with self.subTest(tail=tail):
                self.assertIsNone(parse("Figure B23"+tail))

    def test_title_and_marker_punctuation(self):
        _, doc, a, b = self.pair("Figure B23", "Figure B23: Continued operation under load.")
        self.assertFalse(b["continued"])
        self.assertEqual(edges(doc), [])
        self.assertEqual(parse("Table B23(J) (Continued.): Detail."), ("table", "B23(J)", True))
        self.assertEqual(parse("Fig. 2.1-A (continued)."), ("figure", "2.1-A", True))

    def test_uncertain_suffix_cannot_become_parent(self):
        for name in ("B23(J", "B23()", "B23(J)(K)", "B23 (J)", "2.1--A", "2.1-", "2.1-A/B",
                     "B23(J)K", "B23[1]", "B23(JJ)", "B23.1.A", "B23(continuedX)"):
            with self.subTest(name=name):
                self.assertIsNone(parse("Figure "+name))

    def test_cli_withholds_qualified_orphan_even_with_pinned_decision(self):
        raw = sheets("Figure B23(J)", "Figure B23(J) (continued)")
        with TemporaryDirectory() as folder:
            source, doc, decision, target = [Path(folder)/n for n in ("in.pdf", "m", "d", "view.png")]
            source.write_bytes(raw)
            cmd = [sys.executable, "-B", *(["-O"] if sys.flags.optimize else []), "-m", "tools.assets8a"]
            made = subprocess.run(cmd+["inventory", "--pdf", source, "--sha256", sha256(raw).hexdigest(),
                                      "--scope", "studio", "--document", "book", "--edition", "r1",
                                      "--version", "v1", "--pages", "2", "--output", doc],
                                  capture_output=True, check=True)
            digest = json.loads(made.stdout)["pin"]
            item, = json.loads(doc.read_bytes())["assets"]
            decision.write_bytes(canonical(dict(schema="review8a/v1", manifest=digest, ids=[item["id"]])))
            args = cmd+["preview", "--pdf", source, "--manifest", doc, "--pin", digest,
                        "--asset", item["id"], "--output", target]
            bad = subprocess.run(args+["--review", decision, "--review-pin",
                                       sha256(decision.read_bytes()).hexdigest()], capture_output=True)
            self.assertEqual(bad.returncode, 2)
            self.assertFalse(target.exists())
            good = subprocess.run(args, check=True, capture_output=True)
            self.assertEqual(json.loads(good.stdout)["mode"], "page")
