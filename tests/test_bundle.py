"""R17. Exercise the original PDF versions and the bounded, cross-document projection."""
from contextlib import closing
from copy import deepcopy
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from neat import bench, core, fixtures
from neat.store import LocalStore


class Bundle(unittest.TestCase):
    def setUp(self):
        self.store = LocalStore(self.enterContext(TemporaryDirectory()))

    def test_originals_cross_document_see_and_retry(self):
        identifiers = set()
        for edition, first in (("r1", 1), ("r2", 2)):
            ref = bench.stage(self.store, edition)
            event = {"manifest": ref}
            result = core.ingest(self.store, "bench", event)
            manifest = core.decode(self.store.get(ref))
            pins = {k: v["source"] for k, v in manifest["documents"].items()}
            for pin in pins.values():
                self.store.put(pin["key"], b"unrelated latest version")
            self.assertEqual(core.ingest(self.store, "bench", event), result)
            index, raw = core.load(self.store, "bench", result["build"])
            self.assertEqual(raw, {d: p[0] for d, p in bench.sample(edition).items()})
            self.assertEqual(index["sources"], pins)
            self.assertEqual(set(index["pages"]), {"guide", "atlas"})
            self.assertNotIn("source", index)
            assets = {a["key"]: a for a in index["assets"]}
            for key, target, document in (("latch service", "F21A", "atlas"),
                                          ("purge lamp", "ready light", "guide")):
                self.assertEqual(assets[key]["document"], "guide")
                self.assertEqual(assets[key]["see"], target)
                self.assertEqual(assets[target]["document"], document)
            self.assertEqual([(p["document"], p["page"], p["label"]) for p in assets["F21A"]["parts"]],
                             [("atlas", first, "S-1"), ("atlas", first + 1, "S-2")])
            self.assertEqual(assets["status flag"]["parts"][0]["method"], "ocr")
            for asset in assets.values():
                self.assertEqual(asset["id"], core.identify("asset", result["build"], asset["document"],
                                                          asset["key"], asset["kind"]))
                for part in asset["parts"]:
                    loc = {k: v for k, v in part.items() if k != "id"}
                    self.assertEqual(part["id"], core.identify("evidence", asset["id"], loc))
                for row in [asset, *asset["parts"]]:
                    self.assertEqual(row["document"], asset["document"])
                    self.assertNotIn(row["id"], identifiers)
                    identifiers.add(row["id"])

    def test_each_read_needs_every_original(self):
        ref = bench.stage(self.store)
        build = core.ingest(self.store, "bench", {"manifest": ref})["build"]
        index, raw = core.load(self.store, "bench", build)
        with closing(sqlite3.connect(self.store.path)) as db:
            for document, pin in index["sources"].items():
                # Damage exactly one version in this test's temporary SQLite store.
                for body in (b"truncated", raw[document]):
                    db.execute("UPDATE objects SET body=? WHERE name=? AND version=?",
                               (body, pin["key"], pin["version"]))
                    db.commit()
                    if body == b"truncated":
                        with self.assertRaisesRegex(ValueError, "digest"):
                            core.load(self.store, "bench", build)
                    else:
                        self.assertEqual(core.load(self.store, "bench", build)[1], raw)

    def test_invalid_original_blocks_completion(self):
        ref = bench.stage(self.store)
        for change in ({"version": "absent"}, {"sha256": "0" * 64}):
            doc = core.decode(self.store.get(ref))
            doc["documents"]["atlas"]["source"].update(change)
            bad = self.store.put(ref["key"], core.canonical(doc))
            build = core._header(doc, bad, "bench")
            with self.assertRaises(ValueError):
                core.ingest(self.store, "bench", {"manifest": bad})
            self.assertIsNone(self.store.read("BUILD#bench#" + build))

    def test_page_inventory_and_redirects_require_local_evidence(self):
        ref = bench.stage(self.store)
        doc = core.decode(self.store.get(ref))
        build = core.ingest(self.store, "bench", {"manifest": ref})["build"]
        index, _ = core.load(self.store, "bench", build)
        pages = index["pages"]
        for bad in ({"guide": pages["guide"]}, {**pages, "other": pages["atlas"]},
                    {"guide": pages["atlas"], "atlas": pages["guide"]}):
            with self.assertRaises(ValueError):
                core.project(doc, bad, ref, "bench")
        assets = doc["documents"]["guide"]["assets"]
        redirect = next(a for a in assets if a["key"] == "latch service")
        redirect["see"] = "F21B"  # A valid destination, contradicted by the printed redirect.
        with self.assertRaises(ValueError):
            core.project(doc, pages, ref, "bench")

    def test_invalid_manifest_rejected_before_extraction(self):
        ref = bench.stage(self.store)
        manifest = core.decode(self.store.get(ref))
        for change in (
            lambda m: m.update(schema=True),
            lambda m: m.update(source={}),
            lambda m: m["documents"].pop("guide"),
            lambda m: m["documents"].update({"bad name": m["documents"].pop("guide")}),
            lambda m: m["documents"]["atlas"].update(untrusted=True),
            lambda m: m["documents"]["atlas"].update(source=m["documents"]["guide"]["source"]),
            lambda m: m["documents"]["guide"]["source"].update(key="sources/bench/r2/guide.pdf"),
            lambda m: m["documents"]["guide"]["source"].update(version="null"),
        ):
            changed = deepcopy(manifest)
            change(changed)
            bad = self.store.put(ref["key"], core.canonical(changed))
            with self.assertRaises(ValueError):
                core._manifest(self.store, "bench", bad)

    def project(self, entries):
        """Single-page projections isolate graph checks from PDF parsing."""
        docs, pages = {}, {}
        for name, terms in entries.items():
            assets, lines = [], ["Page A"]
            for key, target in terms.items():
                quote = key + ": " + ("See " + target if target else "definition") + "."
                item = dict(key=key, kind="definition", parts=[dict(index=0, quote=quote)])
                if target:
                    item["see"] = target
                assets.append(item)
                lines.append(quote)
            pages[name] = [dict(method="native", lines=lines)]
            pin = self.store.put(f"sources/bench/r1/{name}.pdf", core.canonical(lines))
            docs[name] = dict(source=pin, labels=["A"], assets=assets)
        doc = dict(schema=2, scope="bench", edition="r1", documents=docs)
        ref = self.store.put("manifests/bench/r1.json", core.canonical(doc))
        return core.project(doc, pages, ref, "bench")

    def test_global_keys_and_cross_document_redirect_limits(self):
        self.project({"a": {"first": "second"}, "b": {"second": "third"}, "c": {"third": None}})
        for bad in (
            {"a": {"first": None}, "b": {"FIRST": None}},
            {"a": {"first": "missing"}, "b": {"second": None}},
            {"a": {"first": "second"}, "b": {"second": "first"}},
            {"a": {"first": "second"}, "b": {"second": "third", "third": "fourth", "fourth": None}},
            {name: {name: None} for name in "abcde"},
        ):
            with self.assertRaises(ValueError):
                self.project(bad)

    def test_total_assets_across_four_originals(self):
        entries = {name: {f"{name}{n}": None for n in range(32)} for name in "abcd"}
        self.assertEqual(len(self.project(entries)["assets"]), 128)
        entries["a"]["extra"] = None
        with self.assertRaises(ValueError):
            self.project(entries)

    def test_schema_one_identity_and_shape(self):
        ref = fixtures.stage(self.store)
        doc = core.decode(self.store.get(ref))
        build = core.ingest(self.store, "stage", {"manifest": ref})["build"]
        index, raw = core.load(self.store, "stage", build)
        self.assertEqual(raw, self.store.get(doc["source"]))
        self.assertEqual(build, core.identify("build", "neat-1.docling-4.7.1.eng-240-psm6",
                                             "stage", "r1", ref, doc["source"]))
        self.assertNotIn("sources", index)
        for asset in index["assets"]:
            self.assertNotIn("document", asset)
            self.assertEqual(asset["id"], core.identify("asset", build, asset["key"], asset["kind"]))
            for part in asset["parts"]:
                self.assertNotIn("document", part)
                loc = {k: v for k, v in part.items() if k != "id"}
                self.assertEqual(part["id"], core.identify("evidence", asset["id"], loc))
