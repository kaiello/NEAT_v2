"""R70/R71. Disposable, synthetic original and completion controls."""
from hashlib import sha256
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from neat import core
from neat.fixtures import _draw
from . import volume_probe, volumes
from .pipeline import Objects


class Staging(unittest.TestCase):
    def setUp(self):
        self.store = Objects(self.enterContext(TemporaryDirectory()))
        sheets = [(str(n), [f"Note {n}."]) for n in range(1, 18)]
        self.pdf = _draw(sheets)
        ref = dict(key="sources/rig/r1/notes.pdf", version="rev-12", sha256=sha256(self.pdf).hexdigest())
        pages = [core.canonical([n, label, "native", ["Page " + label, *lines]]) + b"\n"
                 for n, (label, lines) in enumerate(sheets, 1)]
        part = dict(page=17, label="17", line=2, method="native", quote="Note 17.",
                    occurrence=None, region=None, role="passage")
        self.doc = dict(source=ref, size=len(self.pdf), pages=17, transcript=sha256(b"".join(pages)).hexdigest(),
                        assets=[dict(key="note", kind="text", parts=[part])])
        self.original = lambda wanted: (dict(ref), self.pdf)

    def data(self):
        raw = core.canonical(dict(schema="qualified/v3", scope="rig", edition="r1",
                                  documents={"notes": self.doc}, links=[]))
        return raw, sha256(raw).hexdigest()

    def stage(self, **kw):
        return volumes.stage(self.store, *self.data(), self.original, **kw)

    def test_interrupted_last_write_reuses_exact_windows(self):
        raw, digest = self.data()
        put = self.store.checkpoint

        def stop(key, ref):
            if key.startswith("VOLUME#seal#"):
                raise InterruptedError
            put(key, ref)

        with patch.object(self.store, "checkpoint", stop), self.assertRaises(InterruptedError):
            self.stage()
        self.assertIsNone(self.store.read("VOLUME#seal#" + digest))
        with patch("tools.assets8a.inventory.inventory", side_effect=AssertionError("reparsed")):
            seal = self.stage()
            self.assertEqual(volumes.check(self.store, digest, seal), raw)
            with patch.object(self.store, "put", side_effect=AssertionError("repair")):
                self.assertEqual(self.stage(replay=True), seal)
                self.assertEqual(self.stage(), seal)
                get = self.store.get

                def missing(ref):
                    if "/pages/0017.json" in ref["key"]:
                        raise ValueError("missing immutable page")
                    return get(ref)

                with patch.object(self.store, "get", missing), self.assertRaises(ValueError):
                    self.stage()
        self.assertIsNone(self.store.read("HEAD#rig"))

    def test_review_isolation(self):
        def writes():
            with patch.object(self.store, "put", wraps=self.store.put) as put:
                self.stage()
            pages = {call.args[0] for call in put.call_args_list if "/pages/" in call.args[0]}
            self.assertEqual(len(pages), 17)
            return pages

        first = writes()
        with patch.dict(self.doc["assets"][0], key="edited"):
            self.assertTrue(first.isdisjoint(writes()))

    def test_no_activation_with_missing_page_or_failed_index(self):
        raw, digest = self.data()
        seal = self.stage()
        get = self.store.get

        def run():
            volume_probe.run(None, self.store, raw, digest, seal, self.original, [("note", "notes", 17, "Note 17.")])

        def missing(ref):
            if "/pages/0017.json" in ref["key"]:
                raise ValueError("lost page")
            return get(ref)

        with patch.object(self.store, "get", missing), patch.object(volume_probe.qualified, "load") as load:
            with self.assertRaisesRegex(ValueError, "lost page"):
                run()
            load.assert_not_called()

        engine = Mock()
        with patch.object(volume_probe.qualified, "load", return_value=(engine, None)):
            engine.build.side_effect = ValueError("index failed")
            with self.assertRaisesRegex(ValueError, "index failed"):
                run()

            def drift():
                self.enterContext(patch.object(self.store, "get", missing))
                return dict(assets=1, pages=1, passages=1, visuals=0, online=["fulltext", "vector"])

            engine.build.side_effect = drift
            with self.assertRaisesRegex(ValueError, "lost page"):
                run()
        self.assertIsNone(self.store.read("VOLUME-PROBE#rig"))
        self.assertIsNone(self.store.read("HEAD#rig"))

    def test_physical_continuation_over_window_boundary(self):
        from tests.card8a_occurrences import sheets
        from tools.assets8a.inventory import inventory

        lines = [[f"Note {i}."] for i in range(1, 16)] + [
            ["Figure A1: Front.", "Figure B1: Other."],
            ["Figure A1 (continued): Back."], ["Figure A1 (continued): Final."]]
        pdf = sheets(*(tuple(row) for row in lines))
        # Compare with one contiguous extraction spanning both production windows.
        full = inventory(pdf, "rig", "r1", "notes", "rev-12", [16, 17, 18])
        parts = {}
        for row in full["assets"]:
            page = row["page"]
            self.assertEqual(row["status"], "candidate")
            part = dict(page=page, label=None, line=lines[page-1].index(row["caption"])+1,
                        method="native", quote=row["caption"], occurrence=row["id"], region=None,
                        role="continuation" if row["continued"] else "caption")
            parts.setdefault(row["name"], []).append(part)
        self.assertEqual({key: [p["page"] for p in group] for key, group in parts.items()},
                         {"A1": [16, 17, 18], "B1": [16]})
        transcript = b"".join(core.canonical([n, None, "native", row])+b"\n" for n, row in enumerate(lines, 1))
        ref = dict(self.doc["source"], sha256=sha256(pdf).hexdigest())
        self.doc.update(source=ref, pages=18, size=len(pdf), transcript=sha256(transcript).hexdigest(),
                        assets=[dict(key=k, kind="figure", parts=v) for k, v in parts.items()])
        self.original = lambda wanted: (ref, pdf)
        seal = self.stage()
        self.assertEqual(self.stage(replay=True), seal)
        with patch.dict(self.doc, assets=self.doc["assets"][:1]), self.assertRaises(ValueError):
            self.stage()  # The second same-page caption cannot disappear from approval.
        with patch.dict(parts["A1"][1], occurrence="0"*64), self.assertRaises(ValueError):
            self.stage()

    def test_large_original_is_stage_only(self):
        from io import BytesIO
        from random import Random
        from PIL import Image
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen.canvas import Canvas
        from neat.store import MAX_BYTES

        buf = BytesIO()
        canvas = Canvas(buf, pagesize=(360, 410), invariant=1, pageCompression=1)
        canvas.drawString(12, 376, "Note 1.")
        pixels = Random(42).randbytes(3*1024**2)
        with Image.frombytes("RGB", (1024, 1024), pixels) as image:
            canvas.drawImage(ImageReader(image), 10, 25, 340, 340)
        canvas.showPage()
        canvas.save()
        pdf = buf.getvalue()
        self.assertGreater(len(pdf), MAX_BYTES)
        ref = dict(self.doc["source"], sha256=sha256(pdf).hexdigest())
        transcript = core.canonical([1, None, "native", ["Note 1."]]) + b"\n"
        self.doc.update(source=ref, pages=1, size=len(pdf), transcript=sha256(transcript).hexdigest())
        self.doc["assets"][0]["parts"][0].update(page=1, label=None, line=1, quote="Note 1.")
        self.original = lambda wanted: (ref, pdf)
        seal = self.stage()
        self.assertEqual(self.stage(replay=True), seal)
        with patch.object(volume_probe.qualified, "load") as load, self.assertRaises(ValueError):
            volume_probe.run(None, self.store, *self.data(), seal, self.original, [("note", "notes", 1, "Note 1.")])
        load.assert_not_called()
        self.assertIsNone(self.store.read("VOLUME-PROBE#rig"))

    def test_identity_and_approval(self):
        raw, digest = self.data()
        with self.assertRaises(ValueError):
            volumes.stage(self.store, raw, "0"*64, self.original)
        with self.assertRaises(ValueError):
            self.stage(replay=True)
        for original in (lambda ref: (dict(ref, version="other"), self.pdf),
                         lambda ref: (ref, self.pdf[:-5] + b"wrong")):
            with self.assertRaises(ValueError):
                volumes.stage(self.store, raw, digest, original)
        self.assertIsNone(self.store.read("VOLUME#seal#" + digest))

    def test_coverage_and_late_anchor(self):
        for bad in (dict(transcript="0"*64), dict(pages=18)):
            with patch.dict(self.doc, bad), self.assertRaises(ValueError):
                self.stage()
        part, = self.doc["assets"][0]["parts"]
        for bad in (dict(page=16), dict(line=1), dict(quote="Note 18."), dict(label=None)):
            with patch.dict(part, bad), self.assertRaises(ValueError):
                self.stage()
        self.assertIsNone(self.store.read("HEAD#rig"))
