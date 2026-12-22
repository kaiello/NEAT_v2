"""Card 6c development checks. Never access an operator pack here."""
from base64 import b64decode
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import demo, handlers, nlp, query, valve
from neat.connection import local_graph
from neat.local_client import ask, open_source
from neat.store import LocalStore
from tests import card6c_cases as wind
from tests.valve_cases import TRUTH


def _e5_matrix(case):
    if sys.platform != "win32":
        case.matrix(demo.semantic_rank)
        return
    # PDF tests can load Docling before ONNX during Windows discovery.
    # Keep one real, reusable scorer per matrix without changing DLL paths.
    code = """
import sys
from neat import demo
demo._semantic()
from tests.test_card6c import Review, Selection
case = {"Review": Review, "Selection": Selection}[sys.argv[1]]()
case.matrix(demo.semantic_rank)
"""
    subprocess.run([sys.executable, "-B", "-c", code, type(case).__name__],
                   cwd=Path(__file__).resolve().parents[1], check=True, timeout=180)


class MatrixIsolation(unittest.TestCase):
    def test_windows_worker_failure_is_not_a_pass(self):
        for failure in (subprocess.CalledProcessError(1, "worker"),
                        subprocess.TimeoutExpired("worker", 180)):
            with self.subTest(error=type(failure).__name__), patch.object(sys, "platform", "win32"), \
                    patch.object(subprocess, "run", side_effect=failure) as run:
                with self.assertRaises(type(failure)):
                    _e5_matrix(Selection())
                self.assertTrue(run.call_args.kwargs["check"])
                self.assertGreater(run.call_args.kwargs["timeout"], 0)


class Selection(unittest.TestCase):
    def matrix(self, model):
        for question, keys in wind.SUPPORT:
            with self.subTest(question=question):
                status, hits = nlp.select(question, wind.ASSETS, model)
                self.assertIn(status, ("candidates", "sources"))
                self.assertEqual([k for k, _ in hits], keys)
        for question, choices in wind.CLARIFY:
            with self.subTest(question=question):
                self.assertEqual(nlp.select(question, wind.ASSETS, model),
                                 ("ambiguous", sorted(choices)))
        for question in wind.WITHHOLD:
            with self.subTest(question=question):
                self.assertEqual(nlp.select(question, wind.ASSETS, model), ("abstained", []))

    def test_wind_lexical(self):
        self.matrix(None)

    @unittest.skipUnless(os.getenv("NEAT_RANK_TEST") == "1", "requires pinned E5")
    def test_wind_e5(self):
        _e5_matrix(self)

    def test_unresolved_tie_cannot_truncate_or_rank_away_an_option(self):
        bank = [wind.asset(f"Q{n}", f"Figure Q{n}: Service platform.", "figure")
                for n in range(4)]
        for size in (2, 3, 4):
            pool = bank[:size][::-1]
            trace = {}
            got = nlp.select("Find the service platform drawing", pool,
                             lambda q, items: [1.] + [0.] * (len(items) - 1), trace=trace)
            expected = (("ambiguous", sorted(a["key"] for a in pool)) if size <= 3
                        else ("abstained", []))
            self.assertEqual(got, expected)
            self.assertEqual(trace["eligible"], [size])
            self.assertEqual(trace["selected"], [size])

    def test_qualifiers_cannot_borrow_evidence(self):
        for q in ("Show the figure of the inverted parked flow rake.",
                  "Which bearing block is made of titanium?",
                  "Show the stainless steel inlet bearing block",
                  "Is the outlet bearing block made of brass?",
                  "What is the torque for the bearing block?",
                  "Does the bearing block have a grease port?",
                  "From the guide, show the steel inlet bearing block.",
                  "Are there any spare vanes in J4?",
                  "Does J4 include steel pins?"):
            self.assertEqual(nlp.select(q, wind.ASSETS, None), ("abstained", []), q)
        for q, key in (("Is the outlet bearing block made of steel?", wind.OUTLET),
                       ("Does J4 include brass pins?", "J4"),
                       ("Find the parked flow rake drawing in the atlas.", "R7A")):
            self.assertEqual([k for k, _ in nlp.select(q, wind.ASSETS, None)[1]], [key])

    def test_evidence_checks_survive_contrast_and_politeness(self):
        for ranker in (None, lambda _, docs: [.98] + [.5] * (len(docs) - 1)):
            for q in ("Which bearing block is made of stainless steel?",
                      "Show the steel inlet bearing block, not the outlet bearing block.",
                      "Please show the inverted parked flow rake drawing.",
                      "Could you find the inverted parked flow rake drawing?"):
                self.assertEqual(nlp.select(q, wind.ASSETS, ranker), ("abstained", []), q)
            for q, name in (("Which bearing block is made of steel?", wind.OUTLET),
                            ("Find the brass inlet bearing block, not the outlet bearing block.", wind.INLET)):
                self.assertEqual([k for k, _ in nlp.select(q, wind.ASSETS, ranker)[1]], [name])

    def test_pair_must_be_two_valid_distinct_targets(self):
        for q in ("show both R7A and R7A", "show both R7A and R7X",
                  "show both pages for R7A", "show both R7A and R7B in the guide"):
            self.assertEqual(nlp.select(q, wind.ASSETS, None), ("abstained", []), q)


class Review(unittest.TestCase):
    def matrix(self, ranker):
        from tests import card6c_review as cases

        for pool, q, key in cases.SUPPORT:
            with self.subTest(question=q):
                status, hits = nlp.select(q, pool, ranker)
                self.assertIn(status, ("sources", "candidates"))
                self.assertEqual([k for k, _ in hits], [key])
        for pool, q, keys in cases.CLARIFY:
            with self.subTest(question=q):
                self.assertEqual(nlp.select(q, pool, ranker), ("ambiguous", sorted(keys)))
        for pool, q in cases.WITHHOLD:
            with self.subTest(question=q):
                self.assertEqual(nlp.select(q, pool, ranker), nlp.EMPTY)

    def test_review_lexical(self):
        self.matrix(None)

    @unittest.skipUnless(os.getenv("NEAT_RANK_TEST") == "1", "requires pinned E5")
    def test_review_e5(self):
        _e5_matrix(self)

    def test_caption_ties_depend_on_anchors_not_vector_distance(self):
        pool = [a for a in wind.ASSETS if a["kind"] == "figure"]
        q = "Show the caption for the flow rake"
        for scores in ([.94, .93], [1., -.5]):
            for ordered in (pool, pool[::-1]):
                self.assertEqual(nlp.select(q, ordered, lambda *_: scores),
                                 ("ambiguous", ["R7A", "R7B"]))
        with self.assertRaises(ValueError):
            nlp.select(q, pool, lambda *_: [.94, float("nan")])
        image = wind.asset("I4", "Image I4: Flow rake in the extended position.", "image")
        self.assertEqual(nlp.select(q, [pool[0], image], None), nlp.EMPTY)
        # A very close dense score cannot erase a unique grounded qualifier.
        for scores in (None, lambda _, docs: [.91] * len(docs)):
            got = nlp.select(q + " in the parked position", pool, scores)
            self.assertEqual([k for k, _ in got[1]], ["R7A"])

    def test_document_scope_precedes_caption_selection(self):
        more = wind.asset("L9", "Figure L9: Flow rake at the lower stop.", "figure", "annex")
        q = "Show the flow rake caption in the annex"

        def rank(_, docs):
            self.assertEqual(docs, [more["parts"][0]["quote"]])
            return [.9]

        self.assertEqual(nlp.select(q, wind.ASSETS + [more], rank), ("candidates", [("L9", "hybrid")]))
        self.assertEqual(nlp.select(q.replace("annex", "guide"), wind.ASSETS + [more], rank), nlp.EMPTY)

    def test_framing_never_erases_a_second_material_or_qualifier(self):
        for q in ("Show the steel inlet bearing block please.",
                  "Find the steel inlet bearing block in the archive.",
                  "Is the guide's inlet bearing block made of steel?",
                  "Show the outlet bearing block made of brass.",
                  "Look up the steel inlet bearing block entry.",
                  "Show a brass outlet bearing block with a grease port.",
                  "Does the guide's inlet bearing block have a grease port?",
                  "Show the atlas's brass inlet bearing block.",
                  "What is the service life of the inlet bearing block in the guide?"):
            with self.subTest(question=q):
                self.assertEqual(nlp.select(q, wind.ASSETS, None), nlp.EMPTY)
        for q in ("Show the brass inlet bearing block please.",
                  "Is the guide's inlet bearing block made of brass?",
                  "Show the inlet bearing block made of brass.",
                  "Look up the brass inlet bearing block entry."):
            with self.subTest(question=q):
                self.assertEqual(nlp.select(q, wind.ASSETS, None), ("sources", [(wind.INLET, "reference")]))

    def test_introductory_task_does_not_qualify_a_second_sentence(self):
        prefix = "I need to adjust the rotor. "
        for q in ("What is the trim cycle?", "How many seconds for the trim cycle?"):
            self.assertEqual(nlp.select(prefix + q, wind.ASSETS, None),
                             ("sources", [("trim cycle", "reference")]))
        for q in ("Show the steel inlet bearing block.", "Does the zero dial have a latch?",
                  "How many hours for the trim cycle?"):
            self.assertEqual(nlp.select(prefix + q, wind.ASSETS, None), nlp.EMPTY)

    def test_labels_cannot_break_a_caption_tie(self):
        docs = [wind.asset(k, f"Figure {k}: Engine space.", "figure") for k in ("Z8", "Z9(J)")]
        for model in (None, lambda *_: [.98, .81]):
            self.assertEqual(nlp.select("Find the engine space caption.", docs, model),
                             ("ambiguous", ["Z8", "Z9(J)"]))

    def test_qualifier_and_property_must_hold_together(self):
        for q in ("What color is listed for the inlet bearing block in the guide?",
                  "Is the steel inlet bearing block in the guide made of steel?",
                  "Does the brass inlet bearing block have a grease port?"):
            self.assertEqual(nlp.select(q, wind.ASSETS, None), nlp.EMPTY)
        self.assertEqual(nlp.select("Is the brass inlet bearing block made of brass?",
                                    wind.ASSETS, None), ("sources", [(wind.INLET, "reference")]))

    def test_scoped_active_table_subject(self):
        from tests.card6c_review import LOG

        data = LOG + [wind.asset("cap", "cap: a seal.", document="parts")]
        self.assertEqual(nlp.select("What hold is listed for chamber 4 in D9?", data, None), nlp.EMPTY)
        self.assertEqual(nlp.select("Does D9 hold any brass rings?", data, None),
                         ("sources", [("D9", "reference")]))
        for q in ("What voltage does D9 in the ledger list for chamber 4?",
                  "What voltage does D9 list for chamber 4 in the ledger?"):
            self.assertEqual(nlp.select(q, data, None), ("sources", [("D9", "reference")]))
            self.assertEqual(nlp.select(q.replace("ledger", "parts"), data, None), nlp.EMPTY)
            self.assertEqual(nlp.select(q.replace("4", "8"), data, None), nlp.EMPTY)

    def test_family_definition_cannot_offer_a_visual_redirect(self):
        pair = [wind.asset("front duct", "front duct: See H1.", see="H1"),
                wind.asset("rear duct", "rear duct: the exit conduit."),
                wind.asset("H1", "Figure H1: Entrance.", "figure")]
        self.assertEqual(nlp.select("What does duct mean?", pair, None), nlp.EMPTY)


@unittest.skipUnless(os.getenv("NEAT_GRAPH_TEST") == "1", "requires local Neo4j")
class Retrieval(unittest.TestCase):
    def test_card6c_reopen_and_revoke(self):
        access = {"read": ["reader", "limited"], "source": ["reader"]}
        question = "From the guide, which two pages does seat check point to in the schematics?"
        with TemporaryDirectory() as directory, local_graph() as graph:
            rt = handlers.Runtime(LocalStore(directory), "valve", graph, "local", "local")
            old = []
            for offset, edition in enumerate(("r1", "r2")):
                build = demo.build(rt, edition)
                # An edition change inherits the active grant set.
                demo.promote(rt, build, offset, **({} if offset else {"access": access}))
                trace = {}
                got = query.lookup(rt, "reader", {"question": question}, trace=trace)
                self.assertEqual(got, ask(rt, question, edition=edition, generation=offset + 1))
                self.assertEqual(got["candidates"], ["seat check"])
                self.assertEqual([p["via"] for p in got["hits"][0]["path"]],
                                 ["DIRECT", "REFERENCES"])
                self.assertEqual((trace["paths"], trace["evidence"], trace["stage"]), ([2], 3, "done"))
                self.assertNotIn("trace", got)
                expected = [(doc, page + (offset if doc == "schematics" else 0), label, line, text)
                            for doc, page, label, line, text in TRUTH["seat check"] + TRUTH["V32A"]]
                self.assertEqual([(p["document"], p["page"], p["label"], p["line"], p["quote"])
                                  for p in got["evidence"]], expected)
                self.assertEqual(ask(rt, "Show both V32A and V32B")["candidates"], ["V32A", "V32B"])
                self.assertEqual(ask(rt, "Does seat check have a warning buzzer?"), {"status": "abstained"})
                self.assertEqual(ask(rt, question, "outsider"), {"status": "withheld"})
                self.assertEqual(ask(rt, question, edition="r1" if offset else "r2"), {"status": "withheld"})
                self.assertTrue(all("link" not in p for p in ask(rt, question, "limited")["evidence"]))
                for link in old:
                    self.assertEqual(open_source(rt, link)["statusCode"], 404)
                originals = valve.sample(edition)
                old = demo.inspect(rt, got)
                for part, link in zip(got["evidence"], old, strict=True):
                    raw = b64decode(open_source(rt, link)["body"], validate=True)
                    self.assertEqual(raw, originals[part["document"]][0])
                    partial = open_source(rt, link, "bytes=0-4")
                    self.assertEqual((partial["statusCode"], b64decode(partial["body"])), (206, raw[:5]))
                    self.assertEqual(open_source(rt, link, "bytes=0-4", "limited")["statusCode"], 404)

            demo.promote(rt, build, 2, access={"read": [], "source": []})
            self.assertEqual(ask(rt, question), {"status": "withheld"})
            for link in old:
                for value in (None, "bytes=0-4"):
                    self.assertEqual(open_source(rt, link, value)["statusCode"], 404)
