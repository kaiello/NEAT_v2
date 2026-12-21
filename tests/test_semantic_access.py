"""R07, R08, R15. Multi-hit authorization with real handlers and local Neo4j."""
from base64 import b64decode
from dataclasses import replace
import json
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import handlers
from neat.connection import local_graph
from neat.fixtures import stage
from neat.local_client import ask, open_source
from neat.store import LocalStore


COMPARE = "Compare B16A and B23(J)"
PARAPHRASE = "blue pen in a green container"
MARKER = "Blue marker inside green tray."


def marker_scores(quotes):
    # A controlled ranker tests policy and timing independently of E5 quality.
    return [1.0 if MARKER in quote else 0.0 for quote in quotes]


@unittest.skipUnless(os.getenv("NEAT_GRAPH_TEST") == "1", "requires local Neo4j Community")
class SemanticAccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = cls.enterClassContext(local_graph())

    def setUp(self):
        store = LocalStore(self.enterContext(TemporaryDirectory()))
        self.rt = handlers.Runtime(store, "stage", self.graph, "local", "local")
        self.one = self.build("r1")
        self.publish(self.one, 0, ["reader", "limited"], ["reader"])

    def build(self, edition):
        ref = stage(self.rt.store, edition)
        return handlers.ingest({"manifest": ref}, None, runtime=self.rt)["build"]

    def publish(self, build, expected, readers=None, source=None):
        event = {"build": build, "expected": expected}
        if readers is not None:
            event["access"] = {"read": readers, "source": source}
        return handlers.index(event, None, runtime=self.rt)

    def assert_denied(self, link, who):
        for value in (None, "bytes=0-4"):
            with self.subTest(who=who, byte_range=value):
                response = open_source(self.rt, link, value, who)
                self.assertEqual(response["statusCode"], 404)
                self.assertEqual(json.loads(response["body"]), {"status": "withheld"})
                self.assertNotIn("Content-Range", response["headers"])

    def test_scope_edition_generation_and_grant_precede_ranking(self):
        self.publish(self.build("r2"), 1)
        seen = []

        def rank(term, quotes):
            seen.extend(quotes)
            return marker_scores(quotes)

        rt = replace(self.rt, ranker=rank)
        for runtime, who, pins in (
            (replace(rt, scope="elsewhere"), "reader", {}),
            (rt, "reader", {"edition": "r1"}),
            (rt, "reader", {"generation": 1}),
            (rt, "outsider", {}),
        ):
            with self.subTest(scope=runtime.scope, who=who, pins=pins):
                self.assertEqual(ask(runtime, PARAPHRASE, who, **pins), {"status": "withheld"})
                self.assertEqual(seen, [])

        result = ask(rt, PARAPHRASE, edition="r2", generation=2)
        self.assertEqual(result["status"], "candidates")
        self.assertIn("marker", result["candidates"])
        self.assertIn("paper kite at launch.", "\n".join(seen))
        self.assertNotIn("paper kite at rest.", "\n".join(seen))
        self.assertIn((MARKER, 7), [(p["quote"], p["page"]) for p in result["evidence"]])

    def test_revocation_during_scoring_withholds_the_response(self):
        def revoke(term, quotes):
            self.publish(self.one, 1, ["limited"], [])
            return marker_scores(quotes)

        result = ask(replace(self.rt, ranker=revoke), PARAPHRASE)
        self.assertEqual(self.rt.store.read("HEAD#stage")["generation"], 2)
        self.assertEqual(result, {"status": "withheld"})
        self.assertEqual(ask(self.rt, "green tray"), {"status": "withheld"})

    def test_limited_reader_sees_evidence_without_any_source_links(self):
        for question, status in ((COMPARE, "sources"), ("green tray", "candidates")):
            with self.subTest(question=question):
                full = ask(self.rt, question)
                limited = ask(self.rt, question, "limited")
                self.assertEqual((full["status"], limited["status"]), (status, status))
                self.assertTrue(full["evidence"])
                self.assertEqual([p["id"] for p in limited["evidence"]],
                                 [p["id"] for p in full["evidence"]])
                self.assertNotIn("/pilot/v1/source/", json.dumps(limited))
                for piece in limited["evidence"]:
                    self.assertNotIn("link", piece)
                for piece in full["evidence"]:
                    self.assert_denied(piece["link"], "limited")

    def test_rollback_preserves_source_revocation_even_for_restored_evidence(self):
        original = ask(self.rt, COMPARE)
        self.assertEqual(original["status"], "sources")
        self.assertCountEqual(original["candidates"], ["B16A", "B23(J)"])
        self.assertEqual(len(original["hits"]), 2)
        self.assertCountEqual([(p["asset"], p["page"]) for p in original["evidence"]],
                              [("B16A", 2), ("B23(J)", 3), ("B23(J)", 4)])
        old = next(p for p in original["evidence"] if p["page"] == 4)
        self.assertEqual(old["label"], "B-2")
        self.assertEqual(open_source(self.rt, old["link"])["statusCode"], 200)

        two = self.build("r2")
        self.publish(two, 1)
        self.publish(two, 2, ["reader", "limited"], ["limited"])
        self.publish(self.one, 3)
        restored = ask(self.rt, COMPARE, "limited", edition="r1", generation=4)
        current = next(p for p in restored["evidence"] if p["id"] == old["id"])
        self.assertNotEqual(current["link"], old["link"])
        # A still-authorized reader cannot use an earlier generation's link.
        self.assert_denied(old["link"], "limited")
        # The original reader retains read access but lost whole-document access.
        self.assertEqual(ask(self.rt, COMPARE)["status"], "sources")
        self.assert_denied(old["link"], "reader")
        self.assert_denied(current["link"], "reader")
        pdf = open_source(self.rt, current["link"], "bytes=0-4", "limited")
        self.assertEqual(pdf["statusCode"], 206)
        self.assertEqual(b64decode(pdf["body"]), b"%PDF-")

    def test_one_invalid_path_withholds_all_hits(self):
        resolve = self.graph.resolve
        seen = []

        def corrupt_second(scope, build, edition, ticket, subject, key):
            path = resolve(scope, build, edition, ticket, subject, key)
            if key not in seen:
                seen.append(key)
            if len(seen) == 2 and key == seen[1]:
                # The database returned a real path. Damage only the evidence binding.
                path[-1]["evidence"][-1] = "0" * 64
            return path

        with patch.object(self.graph, "resolve", side_effect=corrupt_second):
            result = ask(self.rt, COMPARE)
        self.assertCountEqual(seen, ["B16A", "B23(J)"])
        self.assertEqual(result, {"status": "withheld"})

    def test_alias_expansion_deduplicates_shared_destination(self):
        result = ask(self.rt, "Find pull angle and drag angle")
        self.assertEqual(result["candidates"], ["pull angle", "drag angle"])
        self.assertEqual([piece["asset"] for piece in result["evidence"]], ["pull angle", "drag angle"])
        redirect, direct = result["hits"]
        self.assertEqual(redirect["path"][1]["evidence"], direct["path"][0]["evidence"])
        self.assertEqual(redirect["path"][1]["via"], "SEE_ALSO")
        self.assertEqual(direct["path"][0]["via"], "DIRECT")
        for piece in result["evidence"]:
            self.assertEqual(open_source(self.rt, piece["link"])["statusCode"], 200)

    def test_target_reference_requires_the_actual_edge(self):
        question = "Which figure does toe temper point to?"
        found = ask(self.rt, question)
        self.assertEqual([step["via"] for step in found["hits"][0]["path"]], ["DIRECT", "REFERENCES"])
        self.assertEqual([piece["page"] for piece in found["evidence"]], [1, 3, 4])
        self.assertEqual(ask(replace(self.rt, follow=False), question), {"status": "abstained"})
        self.assertEqual(ask(self.rt, "Which table does toe temper point to?"), {"status": "abstained"})

    def test_no_second_rank_after_first_call_revokes_reader(self):
        calls = []

        def revoke(term, quotes):
            calls.append(term)
            if len(calls) == 1:
                self.publish(self.one, 1, [], [])
            return marker_scores(quotes)

        got = ask(replace(self.rt, ranker=revoke), "green tray and puppet inventory")
        self.assertEqual(got, {"status": "withheld"})
        self.assertEqual(len(calls), 1)

    def test_original_navigation_obeys_the_same_release_and_reader_fence(self):
        query = "Please retrieve both original pages of Figure B23(J)."
        found = ask(self.rt, query)
        self.assertEqual(found["status"], "sources")
        self.assertEqual(found["view"], "original_page_only")
        self.assertEqual([(p["page"], p["label"]) for p in found["evidence"]],
                         [(3, "B-1"), (4, "B-2")])
        self.assertEqual(ask(self.rt, "Show Figure B23(J)")["status"], "verified")
        for piece in found["evidence"]:
            self.assertEqual(open_source(self.rt, piece["link"])["statusCode"], 200)
            self.assert_denied(piece["link"], "limited")
        self.assertEqual(ask(self.rt, "Show both pages of B16A"), {"status": "abstained"})
        self.assertEqual(ask(self.rt, "What does Figure B23(J) show?"), {"status": "abstained"})
        self.assertEqual(ask(self.rt, query, "outsider"), {"status": "withheld"})
        self.publish(self.build("r2"), 1)
        self.assertEqual(ask(self.rt, query, generation=1), {"status": "withheld"})
        for piece in found["evidence"]:
            self.assert_denied(piece["link"], "reader")
        moved = ask(self.rt, query, edition="r2", generation=2)
        self.assertEqual([p["page"] for p in moved["evidence"]], [4, 5])
