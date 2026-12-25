"""R07/R13/R15/R17. Search only current, authorized member editions."""
from hashlib import sha256
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from neat import nlp
from tools.indexed import reader, selection
from . import edition_fixture, edition_reader, editions, source_blocks
from .pipeline import Objects


class Collection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = Objects(cls.enterClassContext(TemporaryDirectory()))
        raw, originals = edition_fixture.fixture()
        approved = sha256(raw).hexdigest()
        plan = editions.parse(raw, approved)
        refs, grants = {}, {}
        for mid, member in plan.members.items():
            refs[mid] = source_blocks.freeze(cls.store, member.ref, member.size,
                                             edition_fixture.opened(originals, member.ref))
            allowed = ["viewer"]
            if member.index["edition"] != "r3":
                allowed.append("atlas")
            if member.index["edition"] != "r2":
                allowed.append("partial")
            grants[mid] = dict(read=[*allowed, "limited"], source=allowed)
        seal = editions.stage(cls.store, raw, approved, refs)
        ready = lambda engine: dict(assets=len(engine.assets), pages=len(engine.pages),
                                    passages=len(engine.rows), visuals=0, online=["fulltext", "vector"])
        with patch.object(editions, "preflight"), patch.object(editions.embeddings, "encode", side_effect=lambda lines:
                dict(rows=[dict(sha256=sha256(line.encode()).hexdigest(), vector=[1.] + [0.]*383) for line in lines])), \
                patch.object(editions.native.Native, "build", autospec=True, side_effect=ready), \
                patch.object(editions.native.Native, "verify", autospec=True, side_effect=ready):
            graph = MagicMock()
            cls.live = editions.activate(cls.store, graph, raw, approved, seal, grants,
                                         expected=0, operator="viewer")

        # Supply the disposable driver's SHOW INDEXES result to the real Source check.
        indexes = []
        for engine in cls.live.engines.values():
            for lane, (label, fields, dimensions) in engine.schemas.items():
                config = ({"vector.dimensions": dimensions, "vector.similarity_function": "COSINE",
                           "vector.quantization.enabled": False} if dimensions else {"fulltext.eventually_consistent": False})
                indexes.append(dict(name=engine._name(lane), type=lane.upper(), entityType="NODE",
                                    labelsOrTypes=[label], properties=fields, state="ONLINE", populationPercent=100,
                                    options=dict(indexConfig=config)))
        cls.session = graph.driver.session.return_value.__enter__.return_value
        cls.session.run.return_value = indexes

    def setUp(self):
        self.scope, self.actor = "rig", "viewer"
        self.reader = edition_reader.Reader(self.live, lambda: (self.scope, self.actor))
        self.calls = []
        self.rank = self.enterContext(patch.object(editions.native.Native, "nominate", autospec=True,
                                                   side_effect=self.nominate))

    def nominate(self, engine, who, text, *, edition, generation):
        self.assertEqual((who, edition, generation), (self.actor, engine.head["edition"], 1))
        self.assertEqual(engine.current(who), engine.head)
        self.calls.append(edition)
        return list(engine.inventory.by_key)

    def test_open_wording_order_and_exact_reopen(self):
        result = self.reader.ask("Show the definition about the green strip and show the definition about the red strip")
        self.assertEqual(result["status"], "sources")
        rows = result["evidence"]
        self.assertEqual([(r["quote"], r["edition"]) for r in rows],
                         [("L1: Green strip.", "r2"), ("G3: Red strip.", "r3")])
        for row in rows:
            self.assertEqual((row["page"], row["index"], row["label"]), (2, 1, "2"))
            self.assertEqual(sha256(b"".join(self.reader.open(row["locator"]).body)).hexdigest(), row["sha256"])
            self.assertEqual((row["part_role"], row["role"]), ("passage", "support"))
            self.assertNotIn("link", row)
        self.assertCountEqual(self.calls, ["r1", "r2", "r3"]*2)

    def test_clarifies_before_choosing_an_edition(self):
        result = self.reader.ask("Where is the definition of L1?")
        self.assertEqual(result["status"], "ambiguous")
        self.assertTrue(result["clarification"])
        self.assertNotIn("evidence", result)
        self.assertEqual({(p["edition"], p["version"]) for p in result["options"]},
                         {("r1", "printing-1"), ("r2", "printing-2")})
        self.calls.clear()
        first = self.reader.ask("What is L1 in atlas r1 printing-1?")
        self.assertEqual(first["evidence"][0]["quote"], "L1: Blue strip.")
        self.assertEqual(self.calls, ["r1"])
        self.assertEqual(self.reader.ask("What is L1 in atlas r1 printing-2?"), dict(status="abstained"))
        self.assertEqual(self.calls, ["r1"])

    def test_never_shorten_a_pin_or_key(self):
        for question in ("What is L1 in atlas r1 printing-1.?", "Show G3.?", "Show G3."):
            with self.subTest(question=question):
                self.assertEqual(self.reader.ask(question), dict(status="abstained"))
        self.assertFalse(self.calls)

    def test_omitted_competitor_never_selects_surviving_revision(self):
        self.rank.side_effect = lambda engine, *a, **kw: (
            [] if engine.head["edition"] == "r2" else self.nominate(engine, *a, **kw))
        self.assertEqual(self.reader.ask("What is L1?"), dict(status="abstained"))
        self.assertEqual(self.reader.ask("Show G3")["status"], "sources")

    def test_overflow_in_one_edition_vetoes_apparent_unique_hit(self):
        self.actor = "atlas"
        question = "Show the definition about the strip"
        engine, = [e for e in self.live.engines.values() if e.head["edition"] == "r2"]
        # Simulate a larger member at the single-release boundary. Exercise its
        # actual selector with all four owners ranked, and real delivery for r1.
        assets = [dict(key=f"L{i}", kind="definition", document="atlas",
                       parts=[dict(id=str(i), quote=f"L{i}: Green strip.")]) for i in range(1, 5)]
        inventory = nlp.Inventory(assets)
        status, _ = selection.select(question, assets, list(inventory.by_key), keep_matches=True)
        self.assertEqual(status, "abstained")
        lookup = reader.Reader.lookup

        def enlarged(api, who, body):
            if api.adapter.engine.inventory is inventory:
                return dict(status=status)
            return lookup(api, who, body)

        with patch.object(engine, "inventory", inventory), patch.object(reader.Reader, "lookup", enlarged):
            self.assertEqual(self.reader.ask(question), dict(status="abstained"))

    def test_missing_native_index_cannot_deliver(self):
        with patch.object(self.session, "run", return_value=[]):
            self.assertEqual(self.reader.ask("Show G3"), dict(status="withheld"))

    def test_no_nomination_no_answer(self):
        self.rank.side_effect = lambda *a, **kw: []
        self.assertEqual(self.reader.ask("What is G3?"), dict(status="abstained"))
        self.assertEqual(self.reader.ask("Which definition mentions the green strip?"), dict(status="abstained"))

    def test_no_partial_or_interpreted_answer(self):
        for text in ("Explain figure L1", "What does G3 refer to?", "What does G2 refer to in atlas r2 printing-2?",
                     "What does G2 refer to in the diagram?", "Show G3 and show a missing definition",
                     "What is L1 in atlas r4 latest?", "Show the definition about a violet strip",
                     "Show G3 and show G2 and show G3 and show G2", "X"*241):
            with self.subTest(text=text):
                self.assertEqual(self.reader.ask(text), dict(status="abstained"))

    def test_bridge_requires_both_current_grants(self):
        linked = self.reader.ask("What does G2 refer to?")
        self.assertEqual([(r["key"], r["edition"]) for r in linked["evidence"]], [("G2", "r3"), ("L1", "r2")])
        self.assertEqual([r["role"] for r in linked["evidence"]], ["support", "support"])
        self.calls.clear()
        self.actor = "partial"
        self.assertEqual(self.reader.ask("What does G2 refer to?"), dict(status="withheld"))
        self.assertEqual(self.reader.ask("What is L1?"), dict(status="withheld"))
        self.assertEqual(self.reader.ask("What is L1 in atlas r2 printing-2?"), dict(status="withheld"))
        self.assertEqual(self.reader.ask("Which definition is about a red strip?")["status"], "sources")
        self.assertNotIn("r2", self.calls)
        self.assertTrue(self.calls)

    def test_identity_precedes_ranking_and_changes_stop_it(self):
        for self.scope, self.actor in (("other", "viewer"), ("rig", "limited"), ("rig", "absent")):
            self.assertEqual(self.reader.ask("Show G3"), dict(status="withheld"))
        self.assertFalse(self.calls)
        self.actor = "viewer"

        def switch(*args, **kw):
            keys = self.nominate(*args, **kw)
            self.actor = "limited"
            return keys

        self.rank.side_effect = switch
        self.assertEqual(self.reader.ask("Show G3"), dict(status="withheld"))
        self.assertEqual(len(self.calls), 1)
