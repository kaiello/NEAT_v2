"""R03/R07/R08/R42. Normal releases keep the reader's evidence identities."""
from base64 import b64decode
from hashlib import sha256
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .check import prepare_collection

prepare_collection()

from neat import core
from neat.local_client import ask, open_source
from . import __main__ as cli, pipeline as etl, release
from .hybrid import bridge


class View(unittest.TestCase):
    def test_row_ownership_and_moved_original(self):
        store = etl.Objects(self.enterContext(TemporaryDirectory()))
        rt = release.runtime(store)
        for g, edition in enumerate(("r1", "r2"), 1):
            result = cli._ingest(store, edition, edition, g-1, 2, False)
            release.publish(rt, edition, result["sha256"], g-1)
            pins = dict(edition=edition, generation=g)
            view = release.registry(rt, edition, "reader", **pins)
            self.assertEqual(view.head, store.read("HEAD#bench"))
            self.assertEqual(len(view.entries), 17)
            table = ask(rt, "How many lens caps in T7?", **pins)
            # Legacy Search returns all three. The registry identifies each
            # independently so a selector can distinguish a witness from context.
            header, caps, pads = table["evidence"]
            self.assertEqual([p["quote"] for p in (header, caps, pads)],
                             ["Table T7: Service kit.", f"Lens caps {2*g}", "Foam pads 3"])
            rows = [view.entries[p["id"]] for p in (header, caps, pads)]
            self.assertEqual([r["role"] for r in rows], ["caption", "row", "row"])
            self.assertEqual(len({r["asset"] for r in rows}), 1)
            self.assertEqual({r["header"] for r in rows}, {header["id"]})
            self.assertTrue(rows[0]["occurrence"])
            self.assertEqual(len({r["occurrence"] for r in rows}), 1)
            self.assertEqual([r["region"] for r in rows], [None]*3)
            self.assertEqual(len({p["id"] for p in (header, caps, pads)}), 3)
            source = etl._fixture(edition)["atlas"][0]
            self.assertEqual(rows[1]["source"]["sha256"], sha256(source).hexdigest())
            self.assertEqual(b64decode(open_source(rt, caps["link"])["body"]), source)
            self.assertEqual(ask(rt, "Show T7 lens caps 3", **pins)["status"], "abstained")
            fig, image = (ask(rt, key, **pins)["evidence"][0] for key in ("F21B", "I8"))
            self.assertEqual(fig["page"], image["page"])
            owners = {view.entries[p["id"]]["occurrence"] for p in (fig, image)}
            self.assertNotIn(None, owners)
            self.assertEqual(len(owners), 2)
            guide, first, second = ask(rt, "latch service", **pins)["evidence"]
            self.assertEqual((guide["document"], first["document"], second["document"]), ("guide", "atlas", "atlas"))
            self.assertEqual((first["page"], second["page"]), (g, g+1))
            self.assertEqual(view.entries[second["id"]]["role"], "continuation")
            self.assertNotEqual(view.entries[first["id"]]["occurrence"], view.entries[second["id"]]["occurrence"])
            raw = core.canonical(view.bundle)
            index, anchors, edges = bridge.project(raw, sha256(raw).hexdigest(), lambda d: d == view.bundle)
            self.assertEqual(bridge.route(index, edges, "latch service"), ("redirect", ["latch service", "F21A"]))
            self.assertEqual(len(anchors), 17)
            if g == 1:
                old = second["link"]
            else:
                self.assertEqual(open_source(rt, old)["statusCode"], 404)
            with patch.object(store, "get", side_effect=AssertionError("unauthorized original read")):
                for who, invalid in (("limited", pins), ("reader", dict(pins, generation=True)),
                                     ("reader", dict(pins, edition="unknown"))):
                    with self.assertRaises(ValueError):
                        release.registry(rt, edition, who, **invalid)
                if g == 2:
                    with self.assertRaises(ValueError):
                        release.registry(rt, "r1", "reader", **pins)
