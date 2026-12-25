"""R70/R71. Disposable, synthetic original and completion controls."""
from hashlib import sha256
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core
from neat.fixtures import _draw
from . import volumes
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
