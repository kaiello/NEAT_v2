"""R50–R54. Explicit integration controls, separate from pinned legacy discovery."""
from dataclasses import replace
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from neat import core, evidence, handlers, query
from neat.connection import local_graph
from neat.local_client import ask, open_source, request
from neat.store import LocalStore
from tests.card7a_cases import bundle


class Boundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc, cls.originals = bundle()
        store = LocalStore(cls.enterClassContext(TemporaryDirectory()))
        for name, part in doc["documents"].items():
            raw = cls.originals[name]
            core.require(sha256(raw).hexdigest() == part["source"])
            part["source"] = store.put(f"sources/{doc['scope']}/r1/{name}.pdf", raw)
        ref = store.put(f"manifests/{doc['scope']}/r1.json", core.canonical(doc))
        cls.rt = handlers.Runtime(store, doc["scope"], cls.enterClassContext(local_graph()),
                                  "local", "local")
        cls.build = handlers.ingest(dict(manifest=ref), None, runtime=cls.rt)["build"]
        cls.assets = core.load(store, doc["scope"], cls.build)[0]["assets"]
        cls.access = dict(read=["reader", "limited"], source=["reader"])
        handlers.index(dict(build=cls.build, expected=0, access=cls.access), None, runtime=cls.rt)

    def test_explicit_fast_path_and_no_event_override(self):
        spy = Mock(side_effect=AssertionError)
        rt = replace(self.rt, test_selector=spy)
        self.assertEqual(ask(rt, "Open G27A"), ask(self.rt, "Open G27A"))
        self.assertEqual(ask(rt, "Open G27A")["status"], "verified")
        for field in ("test_selector", "selector"):
            body = dict(question="Find a wick", **{field: "expanded"})
            event = dict(request("reader"), body=json.dumps(body))
            self.assertEqual(handlers.search(event, None, runtime=rt)["statusCode"], 400)
        spy.assert_not_called()

    def test_no_selection_on_denial(self):
        spy = Mock(side_effect=AssertionError)
        rt = replace(self.rt, test_selector=spy)
        for subject, pins in (("outsider", {}), ("reader", {"edition": "r2"}),
                              ("reader", {"generation": 999})):
            self.assertEqual(ask(rt, "Find a wick", subject, **pins), {"status": "withheld"})
        spy.assert_not_called()

    def test_bad_results_never_become_evidence(self):
        q = "Find the green clay pot width in T32"
        pool = evidence.retrieve(q, self.assets, None)
        one = next(x for x in pool.choices if x.key == "T32")
        for choices, decision in (
            ((one,), ("verified", [("T32", "exact")])),
            ((one,), ("sources", [("G55", "reference")])),
            ((one,), ("ambiguous", ["T32", "T32"])),
            ((one,), ("candidates", [("T32", "reference")])),
            ((one,), ("sources", [("T32", "reference")] * 2)),
            ((one,), ("sources", [("T32", "/source/forged")])),
            ((one,) * 9, ("sources", [("T32", "reference")])),
            ((replace(one, part=999),), ("sources", [("T32", "reference")])),
            ((replace(one, passage="invented"),), ("sources", [("T32", "reference")])),
        ):
            def bad(*args):
                return replace(pool, choices=choices), decision
            with self.subTest(decision=decision):
                self.assertEqual(ask(replace(self.rt, test_selector=bad), q), {"status": "withheld"})

    def test_isolated_projection_and_no_fallback(self):
        def modify(question, assets, ranker):
            assets[0]["parts"][0]["quote"] = "invented"
            return evidence.retrieve(question, assets, ranker), ("abstained", [])
        q = "Open the figure G55."
        self.assertEqual(ask(replace(self.rt, test_selector=modify), q), {"status": "withheld"})
        rt = replace(self.rt, test_selector=Mock(side_effect=RuntimeError))
        self.assertEqual(ask(rt, q), {"status": "unavailable"})
        self.assertEqual(self.assets, core.load(self.rt.store, self.rt.scope, self.build)[0]["assets"])

    def test_ranker_cannot_survive_revocation(self):
        from tools.select7a import Probe
        rt = self.rt
        head = query.current(rt, "reader")
        def withdraw(question, passages):
            handlers.index(dict(build=self.build, expected=head["generation"],
                                access=dict(read=[], source=[])), None, runtime=rt)
            return [.9] * len(passages)
        stale = ask(rt, "Open G55")["evidence"][0]["link"]
        probe = Probe("expanded")
        try:
            changed = replace(rt, ranker=withdraw, test_selector=probe)
            self.assertEqual(ask(changed, "Find the ceramic spout figure."), {"status": "withheld"})
            self.assertIsNone(probe.decision)
            self.assertEqual(open_source(rt, stale)["statusCode"], 404)
        finally:
            now = rt.store.read("HEAD#" + rt.scope)
            if now["generation"] != head["generation"]:
                handlers.index(dict(build=self.build, expected=now["generation"],
                                    access=self.access), None, runtime=rt)
        self.assertEqual(open_source(rt, stale)["statusCode"], 404)


class Proposals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc, _ = bundle()
        cls.assets = [dict(a, document=name) for name, item in doc["documents"].items()
                      for a in item["assets"]]

    def test_root_keeps_its_own_witness(self):
        from tools.select7a import Probe
        q = "Which almanac entry refers to the folded straw cover?"
        pool, (status, hits) = Probe("expanded")(q, self.assets, None)
        self.assertEqual(status, "candidates")
        self.assertEqual([k for k, _ in hits], ["summer cover"])
        self.assertLessEqual(len(pool.choices), evidence.LIMIT)
        source = next(c for c in pool.choices if c.key == "summer cover")
        self.assertEqual(source.passage, "summer cover: See G42.")

    def test_negative_qualifier_and_redirect_safety(self):
        from tools.select7a import Probe
        for q in ("Find the green peat pot width in T32",
                  "Which almanac entry refers to the folded glass cover?",
                  "Which nursery entry leads to the folded cork cover?",
                  "Which almanac entry leads to the copper wick?",
                  "Explain the figure of the folded straw cover",
                  "Open both G41 and X99", "How tight is the wick in G27A?"):
            with self.subTest(question=q):
                _, result = Probe("expanded")(q, self.assets, None)
                self.assertEqual(result, ("abstained", []))

    def test_overflow_and_malformed_scores_block(self):
        from tools.select7a import Probe
        copies = [dict(key=f"D{i}", kind="figure", document="map",
                       parts=[dict(page=1, quote=f"Figure D{i}: Green dots.")])
                  for i in range(97)]
        spy = Mock(side_effect=AssertionError)
        pool, decision = Probe("expanded")("Find the green dots figure", copies, spy)
        self.assertTrue(pool.overflow)
        self.assertEqual(decision, ("abstained", []))
        spy.assert_not_called()
        for invalid in ([], [1.1], [True], [float("nan")]):
            with self.assertRaises(ValueError):
                Probe("direct")("Find the green dots figure", copies[:1], lambda *_: invalid)

    def test_truncated_tie_and_unknown_mode(self):
        from tools.select7a import Probe
        copies = [dict(key=f"D{i}", kind="figure", document="map",
                       parts=[dict(page=1, quote=f"Figure D{i}: Green dots.")])
                  for i in range(9)]
        _, result = Probe("expanded")("Find the green dots figure", copies, None)
        self.assertEqual(result, ("abstained", []))
        with self.assertRaises(ValueError):
            Probe("invalid")("Find the green dots figure", copies, None)


class DescriptiveNavigation(unittest.TestCase):
    """R52. Alternate vocabulary and article contrasts outside the measured set."""

    def setUp(self):
        self.assets = [
            dict(key="R8", document="atlas", kind="figure",
                 parts=[dict(page=1, quote="Figure R8: Orange paper crate.")]),
            dict(key="R9", document="atlas", kind="figure",
                 parts=[dict(page=2, quote="Figure R9: Orange metal crate.")]),
            dict(key="loading desk", document="desk", kind="definition", see="R8",
                 parts=[dict(page=1, quote="loading desk: See R8.")]),
        ]

    def test_article_invariance_without_dropping_material(self):
        from tools.select7a import Probe
        for article in ("a", "the", ""):
            q = f"Which desk entry points to {article} paper crate?"
            with self.subTest(article=article):
                _, found = Probe("expanded")(q, self.assets, None)
                self.assertEqual(found, ("candidates", [("loading desk", "lexical")]))
        for article in ("an", "the", ""):
            q = f"Which figure caption mentions {article} orange crate?"
            with self.subTest(article=article):
                _, found = Probe("expanded")(q, self.assets, None)
                self.assertEqual(found, ("ambiguous", ["R8", "R9"]))

    def test_no_unprinted_attribute_or_swapped_destination(self):
        from tools.select7a import Probe
        for q in ("Which desk entry points to a metal crate?",
                  "Which figure caption mentions an orange wooden crate?",
                  "Which desk entry points to a paper crate in desk?"):
            with self.subTest(question=q):
                _, found = Probe("expanded")(q, self.assets, None)
                self.assertEqual(found, ("abstained", []))
