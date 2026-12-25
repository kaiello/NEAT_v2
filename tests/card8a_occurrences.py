"""R61/R62/R67. Exact caption parsing, local occurrence identity and physical frames."""
from copy import deepcopy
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
from tests.card8a_portable import BytesStore
from tools.assets8a import portable
from tools.assets8a.inventory import inventory
from tools.assets8a.preview import preview, review


def sheets(*captions, crop=False, speck=False):
    out = BytesIO()
    pdf = Canvas(out, pagesize=(500, 500), invariant=1)
    for caption in captions:
        pdf.setFillColorRGB(1, 0, 0)
        if speck:
            pdf.rect(10, 10, 25, .1, fill=1, stroke=0)
        if crop:
            pdf.setCropBox((150, 150, 450, 450))
            pdf.rect(185, 300, 220, 100, fill=1, stroke=0)
            pdf.drawString(185, 275, caption)
        else:
            rows = caption if isinstance(caption, tuple) else (caption,)
            for i, text in enumerate(rows):
                pdf.rect(100, 110+190*i, 220, 100, fill=1, stroke=0)
                pdf.drawString(100, 85+190*i, text)
        pdf.showPage()
    pdf.save()
    return out.getvalue()


def observe(raw, pages=None):
    return inventory(raw, "studio", "r1", "book", "v1", pages)


def pin(m):
    return sha256(canonical(m)).hexdigest()


def edges(m):
    return [(e["source"], e["target"]) for e in m["relations"] if e["kind"] == "continues"]


class Captions(unittest.TestCase):
    def withheld(self, raw, m, item):
        self.assertEqual(item["status"], "unresolved")
        with self.assertRaises(ValueError):
            review(m, pin(m), [item["id"]])
        self.assertEqual(preview(raw, m, pin(m), item["id"]).mode, "page")

    def round_trip(self, raw, m):
        store = BytesStore()
        ref = store.put("sources/studio/r1/book.pdf", raw)
        ptr = portable.export(store, m, ref)
        got = portable.load(store, ptr, scope="studio", original=ref)
        self.assertEqual(got["assets"], m["assets"])
        self.assertEqual(got["relations"], m["relations"])

    def test_bare_orphan_never_approvable(self):
        for marker in ("(continued)", "(continued).", "(continued):", "(continued): Bright red.",
                       "continued", "continued.", "– continued", "(Continued) — New detail."):
            with self.subTest(marker=marker):
                raw = sheets("Figure A1 "+marker)
                m = observe(raw)
                item, = m["assets"]
                self.assertEqual((item["name"], item["continued"], item["reason"]),
                                 ("A1", True, "missing_predecessor"))
                self.assertEqual(edges(m), [])
                self.withheld(raw, m, item)

    def test_unrelated_numeric_suffix_does_not_become_a_title(self):
        raw = sheets("Figure 2.1-3", "Figure 2.1 (continued): Bright red.")
        m = observe(raw)
        self.assertEqual([a["name"] for a in m["assets"]], ["2.1-3", "2.1"])
        self.assertEqual(edges(m), [])
        self.withheld(raw, m, m["assets"][1])
        self.round_trip(raw, m)

    def test_exact_matching_figures_and_tables_including_isolated_window(self):
        for kind, name in (("Figure", "2.1-3"), ("Table", "Q7.4-12"), ("Fig.", "B9")):
            with self.subTest(name=name):
                first = f"{kind} {name}"
                raw = sheets(first, first+" (continued)")
                m = observe(raw)
                a, b = m["assets"]
                self.assertEqual([a["name"], b["name"]], [name, name])
                self.assertEqual(edges(m), [(b["id"], a["id"])])
                self.assertTrue(review(m, pin(m), [b["id"]]))
                self.round_trip(raw, m)
                part = observe(raw, [2])
                self.assertEqual(b["id"], part["assets"][0]["id"])
                self.withheld(raw, part, part["assets"][0])

    def test_no_cross_kind_gap_or_ambiguous_caption_joins(self):
        for rows in [("Table A1: Grid.",), ("Figure A1: One.", "Figure B1: Other."),
                     (("Figure A1: One.", "Figure A1: Other."),)]:
            raw = sheets(*rows, "Figure A1 (continued): Bright red.")
            m = observe(raw)
            self.assertEqual(edges(m), [])
            self.withheld(raw, m, m["assets"][-1])
            self.round_trip(raw, m)

    def test_duplicate_captions_keep_distinct_stable_unreviewable_ids(self):
        line = "Figure A1: Bright red."
        raw = sheets("Figure X1: Green.", (line, line), "Figure A1 (continued): Overlay.")
        m = observe(raw)
        pair = [a for a in m["assets"] if a["page"] == 2]
        self.assertEqual(len({a["id"] for a in pair}), 2)
        self.assertEqual([a["reason"] for a in pair], ["duplicate_caption"]*2)
        self.assertEqual(edges(m), [])
        for pages in ([2], [1, 2], [2, 3]):
            narrow = observe(raw, pages)
            actual = [a for a in narrow["assets"] if a["page"] == 2]
            self.assertEqual([a["id"] for a in actual], [a["id"] for a in pair])
            for item in actual:
                self.withheld(raw, narrow, item)
            self.round_trip(raw, narrow)
        self.round_trip(raw, m)

    def test_false_edge_blocks_even_rehashed_local_approval(self):
        m = observe(sheets("Figure A1: Grid.", "Figure A1 (continued): Other."))
        last = m["assets"][-1]
        for mode in ("self", "missing", "duplicate"):
            doc = deepcopy(m)
            edge = doc["relations"].pop()
            if mode == "self":
                doc["relations"].append(dict(edge, target=last["id"]))
            if mode == "duplicate":
                doc["relations"].extend([edge, edge])
            with self.assertRaises(ValueError):
                review(doc, pin(doc), [last["id"]])

    def test_cli_does_not_release_an_orphan_region(self):
        raw = sheets("Figure A1 (continued)")
        with TemporaryDirectory() as name:
            folder = Path(name)
            source, doc, decision, target = [folder / n for n in ("in.pdf", "m", "d", "view.png")]
            source.write_bytes(raw)
            cmd = [sys.executable, "-B", "-m", "tools.assets8a"]
            made = subprocess.run(cmd+["inventory", "--pdf", source, "--sha256", sha256(raw).hexdigest(),
                                       "--scope", "studio", "--document", "book", "--edition", "r1",
                                       "--version", "v1", "--output", doc], check=True, capture_output=True)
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


class Frames(unittest.TestCase):
    def test_displayed_layout_uses_local_crop_frame(self):
        doc = observe(sheets("Figure E6: Detail.", crop=True))
        picture, = doc["layout"]["pictures"]
        box = picture["prov"][0]["bbox"]
        self.assertEqual([box[k] for k in ("l", "b", "r", "t")], [35, 150, 255, 250])
        self.assertEqual(doc["assets"][0]["box"], [185, 300, 405, 400])
        for line in doc["layout"]["texts"]:
            for p in line["prov"]:
                self.assertTrue(all(0 <= p["bbox"][k] <= 300 for k in ("l", "b", "r", "t")))

    def test_subpixel_fill_is_preserved_but_never_selectable(self):
        doc = observe(sheets("Figure E6: Detail.", speck=True))
        self.assertTrue(any(p["box"][0] == 10 and p["pixels"] is None
                            for p in doc["pages"][0]["placements"]))
        self.assertEqual(doc["assets"][0]["status"], "candidate")
