"""R55–R57. Run explicitly with python -B -m unittest tests.card7b_checks."""
from base64 import b64decode
from dataclasses import replace
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from neat import core, handlers, query
from neat.connection import local_graph
from neat.local_client import ask, open_source, request
from neat.store import LocalStore
from tests.card7a_cases import bundle


ENTRY = "Which almanac entry refers to the folded straw cover?"


class EvidenceFirst(unittest.TestCase):
    """Independent controls on the older public greenhouse publication."""

    @classmethod
    def setUpClass(cls):
        doc, cls.originals = bundle()
        store = LocalStore(cls.enterClassContext(TemporaryDirectory()))
        for name, part in doc["documents"].items():
            raw = cls.originals[name]
            core.require(sha256(raw).hexdigest() == part["source"])
            part["source"] = store.put(f"sources/{doc['scope']}/r1/{name}.pdf", raw)
        ref = store.put(f"manifests/{doc['scope']}/r1.json", core.canonical(doc))
        cls.default = handlers.Runtime(store, doc["scope"], cls.enterClassContext(local_graph()),
                                       "local", "local")
        cls.rt = replace(cls.default, selector="evidence_first")
        cls.build = handlers.ingest(dict(manifest=ref), None, runtime=cls.rt)["build"]
        cls.access = dict(read=["reader", "limited"], source=["reader"])
        handlers.index(dict(build=cls.build, expected=0, access=cls.access), None, runtime=cls.rt)

    def test_default_and_request_boundary(self):
        self.assertEqual(self.default.selector, "v3")
        for rt, override in ((self.default, "evidence_first"), (self.rt, "v3")):
            baseline = ask(rt, ENTRY)
            event = dict(request("reader"), httpMethod="POST", body=json.dumps(dict(question=ENTRY)),
                         headers={"X-Selector": override}, selector=override)
            self.assertEqual(json.loads(handlers.search(event, None, runtime=rt)["body"]), baseline)
            for key in ("selector", "test_selector"):
                event["body"] = json.dumps(dict(question=ENTRY, **{key: override}))
                result = handlers.search(event, None, runtime=rt)
                self.assertEqual((result["statusCode"], json.loads(result["body"])),
                                 (400, {"status": "invalid"}))
        self.assertEqual(ask(self.default, ENTRY), ask(replace(self.default, selector="v3"), ENTRY))

    def test_unknown_or_conflicting_modes_fail_even_on_exact_keys(self):
        spy = Mock(side_effect=AssertionError)
        for flags in (dict(selector="unsupported"), dict(test_selector=spy),
                      dict(proposal=spy), dict(previous=True), dict(expand=False)):
            rt = replace(self.rt, ranker=spy, **flags)
            for question in ("Open G27A", ENTRY):
                with self.subTest(flag=next(iter(flags)), question=question):
                    self.assertEqual(ask(rt, question), {"status": "withheld"})
        spy.assert_not_called()

    def test_grants_and_pins_precede_ranking(self):
        spy = Mock(side_effect=AssertionError)
        rt = replace(self.rt, ranker=spy)
        for who, pins in (("outsider", {}), ("reader", {"edition": "r2"}),
                          ("reader", {"generation": 999})):
            self.assertEqual(ask(rt, ENTRY, who, **pins), {"status": "withheld"})
        self.assertEqual(ask(replace(rt, scope="elsewhere"), ENTRY), {"status": "withheld"})
        spy.assert_not_called()

    def test_revocation_during_scoring_stops_lookup_and_reopen(self):
        generation = query.current(self.rt, "reader")["generation"]
        link = ask(self.rt, "Open G27A")["evidence"][0]["link"]

        def revoke(term, windows):
            handlers.index(dict(build=self.build, expected=generation, access=dict(read=[], source=[])),
                           None, runtime=self.rt)
            return [0.9] * len(windows)

        spy = Mock(side_effect=revoke)
        try:
            self.assertEqual(ask(replace(self.rt, ranker=spy), ENTRY), {"status": "withheld"})
            spy.assert_called_once()
            self.assertEqual(ask(self.rt, "Open G27A"), {"status": "withheld"})
            for span in (None, "bytes=5-"):
                self.assertEqual(open_source(self.rt, link, span)["statusCode"], 404)
        finally:
            now = self.rt.store.read("HEAD#" + self.rt.scope)["generation"]
            if now != generation:
                handlers.index(dict(build=self.build, expected=now, access=self.access),
                               None, runtime=self.rt)
        self.assertEqual(open_source(self.rt, link)["statusCode"], 404)

    def test_malformed_scores_do_not_fall_back(self):
        for score in (None, True, 1.1, -1.1, float("nan"), float("inf")):
            with self.subTest(score=score):
                spy = Mock(side_effect=lambda q, windows: [] if score is None else [score] * len(windows))
                self.assertEqual(ask(replace(self.rt, ranker=spy), ENTRY), {"status": "withheld"})
                spy.assert_called_once()

    def test_exact_unknown_and_ambiguous_identifiers(self):
        spy = Mock(side_effect=AssertionError)
        exact = ask(replace(self.rt, ranker=spy), "Open G27A")
        self.assertEqual((exact["status"], exact["candidates"]), ("verified", ["G27A"]))
        spy.assert_not_called()
        for question in ("Open G27C", "Open both G27A and G27C", "Show table G27A"):
            self.assertEqual(ask(self.rt, question), {"status": "abstained"})
        result = ask(self.rt, "Show G27")
        self.assertEqual(set(result), {"status", "candidates"})
        self.assertEqual(result["status"], "ambiguous")
        self.assertCountEqual(result["candidates"], ["G27A", "G27B"])

    def test_redirect_keeps_the_source_and_requires_the_real_edge(self):
        found = ask(self.rt, ENTRY)
        self.assertEqual(found["candidates"], ["summer cover"])
        self.assertEqual([p["asset"] for p in found["evidence"]], ["summer cover", "G42"])
        self.assertEqual([h["via"] for h in found["hits"][0]["path"]], ["DIRECT", "REFERENCES"])
        self.assertEqual(ask(replace(self.rt, follow=False), ENTRY), {"status": "abstained"})
        resolve = self.rt.graph.resolve

        def omit_destination(*args):
            return resolve(*args)[:1]

        with patch.object(self.rt.graph, "resolve", side_effect=omit_destination):
            self.assertEqual(ask(self.rt, ENTRY), {"status": "withheld"})

    def test_row_constraints_do_not_mix(self):
        q = "Find a width of 24 mm for the green clay pot in T32."
        found = ask(self.rt, q)
        self.assertEqual(found["candidates"], ["T32"])
        self.assertEqual([p["quote"] for p in found["evidence"]], [
            "Table T32: Starter pots.", "Green clay pot width 24 mm",
            "Blue peat pot width 18 mm", "Red clay pot height 18 mm"])
        for old, new in (("green", "blue"), ("24", "18"), ("width", "height"), ("mm", "cm")):
            with self.subTest(change=new):
                self.assertEqual(ask(self.rt, q.replace(old, new)), {"status": "abstained"})

    def test_single_caption_and_distinct_pages(self):
        found = ask(self.rt, "Which figure caption mentions a braided cotton wick?")
        self.assertEqual(found["candidates"], ["G27A"])
        for question in ("Which figure caption mentions a cotton wick over the rear lip?",
                         "What does Figure G27A depict?", "Open both original pages of G27B",
                         "Open both original pages of T32"):
            with self.subTest(question=question):
                self.assertEqual(ask(self.rt, question), {"status": "abstained"})

    def test_page_pair_links_reopen_the_original_and_respect_limited_access(self):
        q = "Please retrieve both original pages of Figure G27A."
        full = ask(self.rt, q)
        parts = full["evidence"]
        self.assertEqual([(p["asset"], p["page"], p["label"]) for p in parts],
                         [("G27A", 2, "F-8"), ("G27A", 3, "F-9")])
        limited = ask(self.rt, q, "limited")
        self.assertEqual([p["id"] for p in parts], [p["id"] for p in limited["evidence"]])
        self.assertTrue(all("link" not in p for p in limited["evidence"]))
        for p in parts:
            self.assertTrue(p["link"].endswith(f"#page={p['page']}"))
            for span, code, start in ((None, 200, 0), ("bytes=5-", 206, 5)):
                got = open_source(self.rt, p["link"], span)
                self.assertEqual(got["statusCode"], code)
                self.assertEqual(b64decode(got["body"], validate=True), self.originals["folio"][start:])
                self.assertEqual(open_source(self.rt, p["link"], span, "limited")["statusCode"], 404)

    def test_scope_and_order_are_evidence_constraints(self):
        for text in ("Which figure caption mentions the seed tray under the braided cotton wick?",
                     "Which figure caption mentions a braided cotton wick over the seed tray?",
                     "Which figure caption mentions a braided cotton wick on the seed tray?",
                     "Which entry in the nursery refers to a folded straw cover?",
                     "Which almanac entry refers to the folded straw cover in the nursery?",
                     "Find a width of 18 mm and 24 mm for the green clay pot in T32.",
                     "Open the red clay pot in T32 excluding its height."):
            with self.subTest(question=text):
                self.assertEqual(ask(self.rt, text), {"status": "abstained"})

    def test_proof_requires_the_same_reopened_parts(self):
        from neat import evidence
        index, _ = query.snapshot(self.rt, query.current(self.rt, "reader"))
        pool = evidence.window_pool(ENTRY, index["assets"], None)
        status, hits, proofs = evidence.grounded(pool, False)
        self.assertEqual(len(proofs), 1)
        proof, = proofs
        self.assertEqual((len(proof.route), len(proof.support)), (2, 2))
        for forged in (replace(proof, route=proof.route[:-1]), replace(proof, support=proof.support[1:])):
            with self.assertRaises(ValueError):
                evidence.recheck(ENTRY, index["assets"], pool, False, (status, hits, (forged,)))

    def test_inventory_bounds_and_unranked_ties(self):
        from neat import evidence
        spy = Mock(side_effect=AssertionError)
        def asset(i):
            return dict(id=str(i), kind="figure", key=f"Z{i}", parts=[
                dict(id=str(i), page=1, quote=f"Figure Z{i}: Salt marsh.")])
        question = "Which figure caption mentions the salt marsh?"
        pool = evidence.window_pool(question, [asset(i) for i in range(97)], spy)
        self.assertTrue(pool.overflow)
        spy.assert_not_called()
        tied = evidence.window_pool(question, [asset(i) for i in range(10)], None)
        self.assertEqual(len(tied.choices), 8)
        self.assertTrue(tied.overflow)
        self.assertEqual(evidence.grounded(tied, False), ("abstained", [], ()))
        # Even an apparently authoritative singleton cannot hide a valid alternative.
        two = evidence.window_pool(question, [asset(1), asset(2)], None)
        self.assertEqual(evidence.grounded(replace(two, choices=two.choices[:1]), False),
                         ("abstained", [], ()))

    def test_incomplete_compounds_and_inspection_are_not_navigation(self):
        for text in ("Open G27A and", "Show figures G27A and T32", "What is in Figure G27A?",
                     "What is visible on G27A?", "Open G27A and the", "Open G27A and T32 in the folio"):
            with self.subTest(question=text):
                self.assertEqual(ask(self.rt, text), {"status": "abstained"})

    def test_framed_navigation_retains_order_and_all_modifiers(self):
        items = "brass spout and ceramic spout"
        for command in ("fetch", "please return", "could you retrieve"):
            request = f"Within the nursery, {command} {items}"
            self.assertEqual(ask(self.rt, request)["candidates"], ["brass spout", "ceramic spout"])
            for old, new in (("nursery", "almanac"), ("brass", "blue brass"), ("ceramic", "copper")):
                self.assertEqual(ask(self.rt, request.replace(old, new)), {"status": "abstained"})
