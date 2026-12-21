"""R23/R26/R29. Exercise the actual draft CLI, then re-pin local originals and ingest."""
from contextlib import redirect_stderr
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO, StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from reportlab.pdfgen.canvas import Canvas

from neat import bench, core, fixtures, relay, valve
from neat.store import LocalStore
from tests.paraphrase_cases import PROSE, ROWS


# Load the repository CLI by path even when a package named tools is installed.
CLI = Path(__file__).resolve().parents[1] / "tools/draft_manifest.py"
spec = spec_from_file_location("draft_manifest", CLI)
draft = module_from_spec(spec)
spec.loader.exec_module(draft)


class DraftManifest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.out = self.root / "draft.json"

    def round_trip(self, source, docs):
        args = [sys.executable, "-B", "tools/draft_manifest.py",
                "--scope", source, "--edition", "r1", "--out", str(self.out)]
        for name, (raw, _, _) in docs.items():
            pdf = self.root / f"{name}.pdf"
            pdf.write_bytes(raw)
            args += ["--pdf", str(pdf)] if name is None else ["--doc", f"{name}={pdf}"]
        result = subprocess.run(args, cwd=draft.ROOT, capture_output=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = self.out.read_bytes()
        manifest = core.decode(data)
        self.assertEqual(data, core.canonical(manifest))
        self.assertNotIn(str(self.root).encode(), data)
        self.assertEqual(manifest["schema"], 1 if None in docs else 2)
        store = LocalStore(self.root / "objects")
        for name, (raw, labels, assets) in docs.items():
            entry = manifest if name is None else manifest["documents"][name]
            self.assertEqual(entry["labels"], labels)
            self.assertEqual(entry["source"]["sha256"], sha256(raw).hexdigest())
            self.assertEqual((self.root / f"{name}.pdf").read_bytes(), raw)
            # Headings also appear as text. All authored rows must be present verbatim.
            for asset in assets:
                self.assertIn(asset, entry["assets"])
            entry["source"] = store.put(entry["source"]["key"], raw)
        ref = store.put(f"manifests/{source}/r1.json", core.canonical(manifest))
        build = core.ingest(store, source, {"manifest": ref})["build"]
        return core.load(store, source, build)[0]

    def test_stagecraft(self):
        self.round_trip("stage", {None: fixtures.sample("r1")})

    def test_lumen(self):
        self.round_trip("bench", bench.sample("r1"))

    def test_relay(self):
        index = self.round_trip("relay", relay.sample("r1"))
        self.assertEqual(index["pages"]["diagrams"][-1]["method"], "ocr")
        asset = next(a for a in index["assets"] if a["key"] == "lint brush")
        self.assertEqual((asset["document"], asset["see"]), ("manual", "D14B"))

    def test_valve_four_originals(self):
        index = self.round_trip("valve", valve.sample("r1"))
        assets = {a["key"]: a for a in index["assets"]}
        self.assertEqual(len(assets), 18)
        self.assertEqual([p["quote"] for p in assets["P8"]["parts"]],
                         ["Table P8: Seal kit.", "Retainer rings 4", "Wave springs 6"])
        cloth = assets["chamois cloth"]
        self.assertEqual((cloth["kind"], cloth["document"], cloth["see"]),
                         ("text", "parts", "V32B"))
        self.assertEqual(assets[cloth["see"]]["document"], "schematics")
        for key, doc in (("guide pin", "guide"), ("test probe", "bulletin")):
            self.assertEqual(assets[key]["document"], doc)
            self.assertTrue(assets[key]["parts"][0]["quote"].endswith("silver pad."))

    def test_literal_keys_do_not_steal_later_names(self):
        lines = ["Slide the left lever under the brass cover.",
                 "Lock the right handle under the brass cover."]
        docs = {"notes": relay._draw([(None, lines)]),
                "terms": relay._draw([(None, ["BRASS COVER: a shield.", "LEFT LEVER: the release."])])}
        results = []
        for order in (docs, dict(reversed(docs.items()))):
            bundle = draft.draft("case", "r1", order)["documents"]
            keys = [a["key"].casefold() for doc in bundle.values() for a in doc["assets"]]
            self.assertEqual(len(set(keys)), 4)
            self.assertIn("brass cover", keys)
            self.assertIn("left lever", keys)
            text = bundle["notes"]["assets"]
            for line, asset in zip(lines, text, strict=True):
                self.assertEqual(asset["kind"], "text")
                self.assertIn(asset["key"], line)
            results.append(text)
        self.assertEqual(results[0], results[1])

    def test_frozen_draft_boundaries(self):
        self.assertEqual((len(ROWS), len(PROSE)), (8, 4))
        for line in ROWS:
            with self.subTest(row=line):
                self.assertIsNone(draft.PROSE.search(line))
        for line in PROSE:
            with self.subTest(prose=line):
                self.assertIsNotNone(draft.PROSE.search(line))
                rows = ["Table Q4: Inventory.", *ROWS]
                doc = draft._inventory([{"lines": [*rows, line]}], {})
                table, instruction = doc["assets"]
                self.assertEqual([part["quote"] for part in table["parts"]], rows)
                self.assertEqual(instruction["kind"], "text")
                self.assertEqual(instruction["parts"][0]["quote"], line)

    def test_all_review_rows_in_one_pdf_table(self):
        lines = ["Table Q4: Inventory.", *ROWS]
        output = BytesIO()
        pdf = Canvas(output, pagesize=(480, 400), invariant=1)
        for n, line in enumerate(["Page Q-1", *lines, "Keep the kit dry."]):
            pdf.drawString(28, 360 - 28 * n, line)
        pdf.showPage()
        pdf.save()
        table = dict(key="Q4", kind="table", parts=[dict(index=0, quote=line) for line in lines])
        index = self.round_trip("case", {None: (output.getvalue(), ["Q-1"], [table])})
        rows, prose = index["assets"]
        self.assertEqual([p["quote"] for p in rows["parts"]], lines)
        self.assertEqual(prose["parts"][0]["quote"], "Keep the kit dry.")

    def test_table_cannot_claim_caption_or_broken_continuation(self):
        title = "Table Q4: Inventory."
        for row in ("Figure X8: Diagram.", "Image X4 (continued): Crop.",
                    "Table Q4 (continued)", "Figure Q9 (continued) Missing colon"):
            with self.subTest(row=row):
                lines = [title, row]
                pages = [{"method": "native", "lines": lines}]
                item = dict(key="Q4", kind="table", parts=[dict(index=0, quote=s) for s in lines])
                with self.assertRaises(ValueError):
                    core._asset(item, "build", pages, [None])

    def test_numbered_rows_and_citation_after_table(self):
        rows = ["Table X5: Inventory.", "Seal strips 6.", "Torque 5 N.m."]
        instruction = "Store spares in the bin, see Table P9 for sizes"
        doc = draft.draft("case", "r1", {None: relay._draw([
            ("L-1", [*rows, instruction]), ("L-2", ["Table P9: Sizes.", "Small 2"])])})
        table, prose, sizes = doc["assets"]
        self.assertEqual([part["quote"] for part in table["parts"]], rows)
        self.assertEqual((prose["kind"], prose["parts"][0]["quote"]), ("text", instruction))
        self.assertEqual(prose["see"], sizes["key"])

    def test_prose_ends_inferred_rows(self):
        for line, target in (("Oil the spindle.", None), ("Oil the spindle; repeat", None),
                             ("Oil the spindle per Figure K9", "K9")):
            with self.subTest(line=line):
                rows = ["Table Q4: Inventory.", "Iron clips 3", line, "Loose note"]
                doc = draft.draft("case", "r1", {
                    "list": relay._draw([(None, rows)]),
                    "plates": relay._draw([(None, ["Figure K9: Axle."])])})
                table, instruction, note = doc["documents"]["list"]["assets"]
                self.assertEqual([p["quote"] for p in table["parts"]], rows[:2])
                self.assertEqual(instruction["kind"], "text")
                self.assertEqual(instruction.get("see"), target)
                self.assertEqual(note["kind"], "text")

    def test_draft_output_fence(self):
        for bad in (draft.ROOT / "draft.json", draft.ROOT / "tests" / "draft.json",
                    draft.ROOT / "out" / ".." / "neat" / "draft.json"):
            with self.assertRaises(ValueError):
                draft.destination(bad)
        self.assertEqual(draft.destination(draft.ROOT / "out" / "draft.json"),
                         draft.ROOT / "out" / "draft.json")
        other = self.root / "other"
        (other / ".git").mkdir(parents=True)
        with self.assertRaises(ValueError):
            draft.destination(other / "draft.json")
        messages = self.enterContext(redirect_stderr(StringIO()))
        pdf = self.root / "bad.pdf"
        pdf.write_bytes(b"truncated")
        args = ["--scope", "case", "--edition", "r1", "--out", str(self.out)]
        for request in (["--pdf", str(pdf)], ["--doc", f"a={pdf}"],
                        ["--doc", f"a={pdf}", "--doc", f"a={pdf}"]):
            self.assertEqual(draft.main(args + request), 2)
            self.assertFalse(self.out.exists())
        self.out.write_bytes(b"keep")
        self.assertEqual(draft.main(args + ["--pdf", str(pdf)]), 2)
        self.assertEqual(self.out.read_bytes(), b"keep")
        self.assertNotIn(str(self.root), messages.getvalue())

    def test_unlabelled_pages_and_explicit_prose_edges(self):
        raw = relay._draw([(None, ["Attach the brass clasp; see Image H7.", "Image H7: Hinge."])])
        doc = draft.draft("hinge", "r1", {None: raw})
        self.assertEqual(doc["labels"], [None])
        self.assertEqual(doc["assets"][0]["see"], "H7")
        for invalid in (["Attach the brass clasp; see Table H7.", "Image H7: Hinge."],
                        ["Figure H7 (continued): Orphan."],
                        ["pivot: See unknown."],
                        ["Attach chain; see H7 and Figure H8.", "Image H7: A.", "Figure H8: B."]):
            with self.subTest(lines=invalid), self.assertRaises(ValueError):
                draft.draft("hinge", "r1", {None: relay._draw([(None, invalid)])})
