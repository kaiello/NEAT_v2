"""R58–R60. Reviewed aliases across real local publications and grant changes."""
from base64 import b64decode
from dataclasses import replace
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
import unittest

from neat import core, handlers, semantic
from neat.connection import local_graph
from neat.local_client import ask, open_source, request
from neat.store import LocalStore
from tests.card8_cases import PROPOSALS, PROPOSALS2, bundle


class Lifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = cls.enterClassContext(local_graph())

    def setUp(self):
        store = LocalStore(self.enterContext(TemporaryDirectory()))
        self.rt = handlers.Runtime(store, "pottery", self.graph, "local", "local",
                                   selector="evidence_first", reviewer="reader")
        self.originals, self.pins = {}, {}
        self.one = self.ingest("r1")
        self.access = dict(read=["reader", "limited"], source=["reader"])
        self.publish(self.one, 0, access=self.access)

    def ingest(self, edition):
        doc, originals = bundle(edition)
        self.assertEqual((doc["scope"], doc["edition"]), (self.rt.scope, edition))
        self.originals[edition] = originals
        for name, part in doc["documents"].items():
            raw = originals[name]
            self.assertEqual(sha256(raw).hexdigest(), part["source"])
            key = f"sources/{self.rt.scope}/{edition}/{name}.pdf"
            pin = part["source"] = self.rt.store.put(key, raw)
            self.pins[edition, name] = {k: pin[k] for k in ("version", "sha256")}
        ref = self.rt.store.put(f"manifests/{self.rt.scope}/{edition}.json", core.canonical(doc))
        return handlers.ingest(dict(manifest=ref), None, runtime=self.rt)["build"]

    def publish(self, build, expected, **options):
        event = dict(build=build, expected=expected, **options)
        head = handlers.index(event, None, runtime=self.rt)
        self.assertEqual((head["build"], head["generation"]), (build, expected + 1))

    def approve(self, raw, expected):
        revision = semantic.approve(self.rt, "reader", raw, sha256(raw).hexdigest(), expected=expected)
        self.assertIs(type(revision), int)
        self.assertEqual(revision, expected + 1)
        return replace(self.rt, semantic_revision=revision)

    def assert_denied(self, link, who="reader"):
        for span in (None, "bytes=5-"):
            got = open_source(self.rt, link, span, who)
            self.assertEqual((got["statusCode"], json.loads(got["body"])), (404, {"status": "withheld"}))
            self.assertFalse(got.get("isBase64Encoded"))

    def assert_stale(self, rt):
        for q in ("Open handle jig", "Open firing slab"):
            event = dict(request("reader"), httpMethod="POST", body=json.dumps(dict(question=q)))
            got = handlers.search(event, None, runtime=rt)
            self.assertEqual((got["statusCode"], json.loads(got["body"])), (404, {"status": "withheld"}))

    def check_sources(self, result):
        edition = result["edition"]
        self.assertTrue(result["evidence"])
        for part in result["evidence"]:
            name, link = part["document"], part["link"]
            self.assertEqual(result["sources"][name], self.pins[edition, name])
            self.assertTrue(link.endswith(f"#page={part['page']}"))
            for span, code, start in ((None, 200, 0), ("bytes=5-", 206, 5)):
                got = open_source(self.rt, link, span)
                self.assertEqual(got["statusCode"], code)
                self.assertEqual(b64decode(got["body"], validate=True), self.originals[edition][name][start:])
            self.assert_denied(link, "limited")
            self.assert_denied(link, "outsider")

    def alias(self, rt, name, key, generation, label, page):
        result = ask(rt, "Open " + name)
        self.assertEqual((result["status"], result["candidates"]), ("candidates", [key]))
        self.assertEqual(result["hits"][0]["relevance"], "related")
        self.assertEqual(result["generation"], generation)
        part, = result["evidence"]
        self.assertEqual((part["asset"], part["label"], part["page"]), (key, label, page))
        self.assertEqual(part["quote"], f"{key}: Also called {name}.")
        self.check_sources(result)
        return part["link"]

    def test_draft_withdrawal_and_reapproval_leave_original_rights_separate(self):
        raw = semantic.draft(self.rt, "limited", PROPOSALS)
        self.assertEqual(ask(self.rt, "Open firing slab"), {"status": "abstained"})
        with self.assertRaises(ValueError):
            semantic.approve(self.rt, "limited", raw, sha256(raw).hexdigest(), expected=0)
        self.assert_stale(replace(self.rt, semantic_revision=1))
        active = self.approve(raw, 0)
        link = self.alias(active, "firing slab", "kiln shelf", 1, "L-1", 1)
        self.assertEqual(ask(self.rt, "Open firing slab"), {"status": "abstained"})
        self.assertEqual(ask(active, "Open firing slab", "outsider"), {"status": "withheld"})
        limited = ask(active, "Open firing slab", "limited")
        self.assertEqual(limited["candidates"], ["kiln shelf"])
        self.assertEqual(len(limited["evidence"]), 1)
        self.assertNotIn("link", limited["evidence"][0])

        revision = semantic.withdraw(self.rt, "reader", expected=1)
        self.assertEqual(revision, 2)
        self.assert_stale(active)
        self.assert_stale(replace(self.rt, semantic_revision=revision))
        self.assertEqual(open_source(active, link)["statusCode"], 200)
        exact = ask(self.rt, "Open kiln shelf")
        self.assertEqual(exact["status"], "verified")
        self.assertEqual(exact["evidence"][0]["link"], link)
        self.check_sources(exact)
        with self.assertRaises(ValueError):
            self.approve(raw, revision)
        restored = self.approve(semantic.draft(self.rt, "limited", PROPOSALS), revision)
        self.assert_stale(active)
        self.assertEqual(self.alias(restored, "firing slab", "kiln shelf", 1, "L-1", 1), link)

    def test_edition_change_and_rollback_require_new_approval_and_urls(self):
        two = self.ingest("r2")
        self.assertEqual(self.originals["r1"]["workshop"], self.originals["r2"]["workshop"])
        self.assertNotEqual(self.pins["r1", "workshop"]["version"], self.pins["r2", "workshop"]["version"])
        raw = semantic.draft(self.rt, "limited", PROPOSALS)
        first = self.approve(raw, 0)
        link1 = self.alias(first, "slip strainer", "glaze sieve", 1, "L-4", 2)
        stable = self.alias(first, "ribbon scraper", "trimming loop", 1, "W-5", 1)
        self.alias(first, "forming spatula", "clay paddle", 1, "L-1", 1)

        self.publish(two, 1)
        self.assert_stale(first)
        self.assert_denied(link1)
        self.assert_denied(stable)
        with self.assertRaises(ValueError):
            semantic.draft(self.rt, "limited", PROPOSALS)
        second = self.approve(semantic.draft(self.rt, "limited", PROPOSALS2), 1)
        self.alias(second, "hearth tile", "kiln shelf", 2, "L-1", 1)
        link2 = self.alias(second, "slip strainer", "glaze sieve", 2, "L-4", 3)
        self.assertNotEqual(self.alias(second, "ribbon scraper", "trimming loop", 2, "W-5", 1), stable)
        for question in ("Open firing slab", "Open forming spatula"):
            self.assertEqual(ask(second, question), {"status": "abstained"})

        self.publish(self.one, 2)
        self.assert_stale(second)
        self.assert_stale(first)
        with self.assertRaises(ValueError):
            self.approve(raw, 2)
        rollback = self.approve(semantic.draft(self.rt, "limited", PROPOSALS), 2)
        self.assertEqual(ask(rollback, "Open hearth tile"), {"status": "abstained"})
        self.alias(rollback, "firing slab", "kiln shelf", 3, "L-1", 1)
        link3 = self.alias(rollback, "slip strainer", "glaze sieve", 3, "L-4", 2)
        self.assertEqual(len({link1, link2, link3}), 3)
        for stale in (link1, link2, stable):
            self.assert_denied(stale)

    def test_exact_cross_document_route_and_grant_fence(self):
        active = self.approve(semantic.draft(self.rt, "limited", PROPOSALS), 0)
        route = ask(active, "Open handle jig")
        self.assertEqual(route, ask(self.rt, "Open handle jig"))
        self.assertEqual(route["status"], "verified")
        self.assertEqual([p["via"] for p in route["path"]], ["DIRECT", "REFERENCES"])
        self.assertEqual([(p["asset"], p["document"], p["page"]) for p in route["evidence"]],
                         [("handle jig", "lexicon", 3), ("P62", "workshop", 2)])
        self.check_sources(route)
        alias = self.alias(active, "firing slab", "kiln shelf", 1, "L-1", 1)
        self.publish(self.one, 1, access=dict(read=self.access["read"], source=[]))
        self.assert_stale(active)
        links = [alias] + [part["link"] for part in route["evidence"]]
        for link in links:
            self.assert_denied(link)
            self.assertIn("generation=1", link)
            self.assert_denied(link.replace("generation=1", "generation=2"))
        read_only = ask(self.rt, "Open handle jig")
        self.assertEqual(read_only["path"], route["path"])
        self.assertTrue(all("link" not in p for p in read_only["evidence"]))
        raw = semantic.draft(self.rt, "limited", PROPOSALS)
        with self.assertRaises(ValueError):
            self.approve(raw, 1)
        self.publish(self.one, 2, access=self.access)
        self.assert_stale(active)
        restored = self.approve(semantic.draft(self.rt, "limited", PROPOSALS), 1)
        self.alias(restored, "firing slab", "kiln shelf", 3, "L-1", 1)
        for link in links:
            self.assert_denied(link)
