"""R17/R20. Real handler checks for two originals behind one release ticket."""
from base64 import b64decode
from dataclasses import replace
from hashlib import sha256
import json
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from neat import bench, handlers
from neat.connection import local_graph
from neat.local_client import ask, open_source
from neat.store import LocalStore


WITHHELD = {"status": "withheld"}


def changed(link, **pins):
    """Change a server-visible pin while keeping the original viewer fragment."""
    url = urlsplit(link)
    params = parse_qs(url.query, strict_parsing=True)
    params.update(pins)
    return url._replace(query=urlencode(params, doseq=True)).geturl()


@unittest.skipUnless(os.getenv("NEAT_GRAPH_TEST") == "1", "requires local Neo4j Community")
class BundleAccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = cls.enterClassContext(local_graph())

    def setUp(self):
        store = LocalStore(self.enterContext(TemporaryDirectory()))
        self.rt = handlers.Runtime(store, "bench", self.graph, "local", "local")
        self.refs = {}
        self.one = self.build("r1")
        self.publish(self.one, 0, ["reader", "limited"], ["reader"])

    def build(self, edition):
        ref = bench.stage(self.rt.store, edition)
        docs = json.loads(self.rt.store.get(ref))["documents"]
        self.refs[edition] = {name: doc["source"] for name, doc in docs.items()}
        return handlers.ingest({"manifest": ref}, None, runtime=self.rt)["build"]

    def publish(self, build, expected, readers=None, source=None):
        event = {"build": build, "expected": expected}
        if readers is not None:
            event["access"] = {"read": readers, "source": source}
        return handlers.index(event, None, runtime=self.rt)

    def assert_denied(self, link, who="reader"):
        for byte_range in (None, "bytes=0-7"):
            with self.subTest(who=who, byte_range=byte_range):
                response = open_source(self.rt, link, byte_range, who)
                self.assertEqual(response["statusCode"], 404)
                self.assertEqual(json.loads(response["body"]), WITHHELD)
                self.assertNotIn("Content-Range", response["headers"])

    def assert_originals(self, result, edition, generation, who="reader"):
        originals = bench.sample(edition)
        self.assertNotEqual(originals["guide"][0], originals["atlas"][0])
        self.assertEqual((result["edition"], result["generation"]), (edition, generation))
        self.assertNotIn("source", result)
        self.assertEqual(set(result["sources"]), {"guide", "atlas"})
        for part in result["evidence"]:
            doc, page, link = part["document"], part["page"], part["link"]
            raw = originals[doc][0]
            self.assertEqual(result["sources"][doc], {
                "version": self.refs[edition][doc]["version"], "sha256": sha256(raw).hexdigest()})
            url = urlsplit(link)
            self.assertEqual(url.path, "/pilot/v1/source/" + part["id"])
            self.assertEqual(url.fragment, f"page={page}")
            self.assertEqual(parse_qs(url.query), {
                "edition": [edition], "generation": [str(generation)], "build": [result["build"]],
                "document": [doc], "page": [str(page)]})
            full = open_source(self.rt, link, who=who)
            self.assertEqual(full["statusCode"], 200)
            self.assertEqual(b64decode(full["body"], validate=True), raw)
            # A signature prefix alone cannot distinguish these two PDFs.
            partial = open_source(self.rt, link, "bytes=-96", who)
            self.assertEqual(partial["statusCode"], 206)
            self.assertEqual(partial["headers"]["Content-Range"],
                             f"bytes {len(raw)-96}-{len(raw)-1}/{len(raw)}")
            self.assertEqual(b64decode(partial["body"], validate=True), raw[-96:])

    def test_cross_document_and_same_document_paths(self):
        result = ask(self.rt, "latch service")
        self.assertEqual(result["status"], "verified")
        self.assertEqual([n["via"] for n in result["path"]], ["DIRECT", "REFERENCES"])
        self.assertEqual([(p["document"], p["asset"], p["page"], p["label"], p["quote"])
                          for p in result["evidence"]], [
            ("guide", "latch service", 1, "G-1", "latch service: See F21A."),
            ("atlas", "F21A", 1, "S-1", "Figure F21A: Closed latch."),
            ("atlas", "F21A", 2, "S-2", "Figure F21A (continued): Locking pin on the closed latch."),
        ])
        self.assert_originals(result, "r1", 1)
        same = ask(self.rt, "purge lamp")
        self.assertEqual([n["via"] for n in same["path"]], ["DIRECT", "SEE_ALSO"])
        self.assertEqual([p["asset"] for p in same["evidence"]], ["purge lamp", "ready light"])
        self.assertEqual({p["document"] for p in same["evidence"]}, {"guide"})
        self.assertEqual(same["sources"], {"guide": result["sources"]["guide"]})
        direct = replace(self.rt, follow=False)
        for alias in ("latch service", "purge lamp"):
            self.assertEqual(ask(direct, alias), {"status": "abstained"})
        self.assertEqual(ask(direct, "F21A")["sources"], {"atlas": result["sources"]["atlas"]})

    def test_source_requires_exact_document_build_page_and_grant(self):
        result = ask(self.rt, "latch service")
        guide, atlas, continuation = [p["link"] for p in result["evidence"]]
        # Both documents really have a page 1. The document pin is essential.
        for link in (changed(guide, document="atlas"), changed(atlas, document="guide"),
                     changed(continuation, page=1), changed(atlas, build="0" * 64)):
            self.assert_denied(link)
        limited = ask(self.rt, "latch service", "limited")
        self.assertEqual([p["id"] for p in limited["evidence"]],
                         [p["id"] for p in result["evidence"]])
        self.assertNotIn("/pilot/v1/source/", json.dumps(limited))
        for link in (guide, atlas):
            self.assert_denied(link, "limited")
            self.assert_denied(link, "outsider")

    def test_ineligible_scope_edition_generation_or_subject_never_reaches_ranker(self):
        self.publish(self.build("r2"), 1)
        calls = []

        def rank(term, quotes):
            calls.append("\n".join(quotes))
            return [1.0 if "air cycle" in quote else 0.0 for quote in quotes]

        rt = replace(self.rt, ranker=rank)
        for runtime, who, pins in (
            (replace(rt, scope="elsewhere"), "reader", {}),
            (rt, "reader", {"edition": "r1"}),
            (rt, "reader", {"generation": 1}),
            (rt, "outsider", {}),
        ):
            self.assertEqual(ask(runtime, "air cycle beacon", who, **pins), WITHHELD)
            self.assertEqual(calls, [])
        ask(rt, "air cycle beacon", edition="r2", generation=2)
        self.assertIn("blue beacon", "\n".join(calls))
        self.assertNotIn("green beacon", "\n".join(calls))

    def test_revocation_after_real_traversal_withholds_both_documents(self):
        resolve = self.graph.resolve
        paths = []

        def withdraw(*args, **kwargs):
            path = resolve(*args, **kwargs)
            paths.append([node["via"] for node in path])
            if len(paths) == 1:
                self.publish(self.one, 1, ["limited"], [])
            return path

        with patch.object(self.graph, "resolve", side_effect=withdraw):
            result = ask(self.rt, "latch service")
        self.assertEqual(paths, [["DIRECT", "REFERENCES"]])
        self.assertEqual(result, WITHHELD)
        for key in ("latch service", "F21A"):
            self.assertEqual(ask(self.rt, key), WITHHELD)

    def test_missing_or_changed_original_cannot_yield_a_partial_answer(self):
        get = self.rt.store.get
        for doc in ("guide", "atlas"):
            ref = self.refs["r1"][doc]
            for fault in ("missing", "digest"):
                with self.subTest(doc=doc, fault=fault):
                    reads = []

                    def fail_reopen(pin):
                        if pin == ref:
                            reads.append(pin)
                            if len(reads) > 1:
                                # Fail on readback after a successful first snapshot.
                                if fault == "missing":
                                    raise ValueError("missing original")
                                return get(dict(pin, sha256="0" * 64))
                        return get(pin)

                    with patch.object(self.rt.store, "get", side_effect=fail_reopen):
                        result = ask(self.rt, "latch service")
                    self.assertGreaterEqual(len(reads), 2)
                    self.assertEqual(result, WITHHELD)

    def test_rollback_restores_both_originals_without_restoring_grants(self):
        first = ask(self.rt, "latch service")
        two = self.build("r2")
        self.publish(two, 1)
        second = ask(self.rt, "latch service")
        self.assertEqual([(p["document"], p["page"], p["label"]) for p in second["evidence"]],
                         [("guide", 1, "G-1"), ("atlas", 2, "S-1"), ("atlas", 3, "S-2")])
        self.assert_originals(second, "r2", 2)
        self.publish(two, 2, ["limited"], ["limited"])
        self.publish(self.one, 3)
        self.assertEqual(ask(self.rt, "latch service"), WITHHELD)
        restored = ask(self.rt, "latch service", "limited", edition="r1", generation=4)
        self.assertEqual([p["id"] for p in restored["evidence"]], [p["id"] for p in first["evidence"]])
        self.assert_originals(restored, "r1", 4, "limited")
        for stale in (first, second):
            for part in stale["evidence"]:
                self.assert_denied(part["link"], "limited")
        for part in restored["evidence"]:
            self.assert_denied(part["link"], "reader")
