"""R04/R07/R08/R17. Exact versions, synthetic graph preparation and local delivery."""
from hashlib import sha256
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from neat import core
from . import edition_fixture, edition_reader, editions, source_blocks
from .pipeline import Objects


FIRST = dict(document="atlas", edition="r1", version="printing-1", key="L1")
SECOND = dict(document="atlas", edition="r2", version="printing-2", key="L1")
GUIDE = dict(document="guide", edition="r3", version="printing-3", key="G2")


def digest(raw):
    return sha256(raw).hexdigest()


def query(*targets, follow=False):
    return dict(targets=list(targets), follow=follow)


class Contract(unittest.TestCase):
    def test_combined_evidence_budget_counts_same_key_twice(self):
        raw, _ = edition_fixture.fixture()
        doc = core.decode(raw)
        for member in doc["members"][:2]:
            asset, = member["documents"]["atlas"]["assets"]
            asset["parts"] = [dict(asset["parts"][0], line=n) for n in range(2, 51)]
        raw = core.canonical(doc)
        plan = editions.parse(raw, digest(raw))
        self.assertEqual(edition_reader._select(plan, query(FIRST), lambda mid: None)[0], "verified")
        result = edition_reader._select(plan, query(FIRST, SECOND), lambda mid: None)
        self.assertEqual(result, ("abstained", []))

    def test_pins_and_aggregate_limits(self):
        raw, _ = edition_fixture.fixture()
        with self.assertRaises(ValueError):
            editions.parse(raw, "0"*64)
        for fault in ("alias", "scope", "edition", "empty", "fanout", "version", "witness", "count", "pages", "unknown"):
            doc = core.decode(raw)
            first, second, guide = doc["members"]
            if fault == "alias":
                second["documents"]["atlas"]["source"]["sha256"] = first["documents"]["atlas"]["source"]["sha256"]
            elif fault == "scope":
                doc["scope"] = "other"
            elif fault == "edition":
                second["edition"] = "r1"
            elif fault == "empty":
                doc["members"] = []
            elif fault == "fanout":
                doc["links"] *= 2
            elif fault == "version":
                doc["links"][0]["target"] = FIRST
            elif fault == "witness":
                guide["documents"]["guide"]["assets"][0]["parts"][0]["quote"] = "See L1."
            elif fault == "count":
                doc["members"] *= 6
            elif fault == "pages":
                for m in (first, second):
                    m["documents"]["atlas"]["pages"] = 1024
            else:
                doc["links"][0]["source"]["key"] = "missing"
            bad = core.canonical(doc)
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                editions.parse(bad, digest(bad))


@unittest.skipUnless(os.getenv("NEAT_RANK_TEST") == "1", "requires pinned local tokenizer")
class Tokens(unittest.TestCase):
    def test_prefixed_passages_before_any_index(self):
        raw, _ = edition_fixture.fixture()
        doc = core.decode(raw)
        part = doc["members"][-1]["documents"]["guide"]["assets"][-1]["parts"][0]
        for count in (508, 509, 510):
            part["quote"] = " ".join(["red"]*count)
            raw = core.canonical(doc)
            plan = editions.parse(raw, digest(raw))
            if count == 508:
                self.assertEqual(editions.preflight(plan), 512)
            else:
                with self.assertRaisesRegex(ValueError, "passage_token_limit"):
                    editions.preflight(plan)


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = cls.enterClassContext(TemporaryDirectory())
        cls.store = Objects(folder)
        cls.raw, originals = edition_fixture.fixture()
        cls.pdfs = {ref["sha256"]: pdf for ref, pdf in originals.values()}
        cls.digest, cls.pins = digest(cls.raw), {}
        for m in core.decode(cls.raw)["members"]:
            doc, = m["documents"].values()
            source = doc["source"]
            cls.pins[digest(core.canonical(m))] = source_blocks.freeze(
                cls.store, source, doc["size"], edition_fixture.opened(originals, source))
        cls.seal = editions.stage(cls.store, cls.raw, cls.digest, cls.pins)

    def setUp(self):
        self.actor = "reader"
        self.scope = "rig"
        self.tokens = self.enterContext(patch.object(editions, "preflight", create=True))
        self.access = {k: dict(read=["reader", "former", "limited"], source=["reader", "former"]) for k in self.pins}
        self.loader = self.enterContext(patch.object(editions.qualified, "load", side_effect=self.prepare))
        current = self.store.read("EDITIONS#rig")
        self.generation = current["generation"] if current else 0
        self.live = self.activate()
        self.reader = edition_reader.Reader(self.live, lambda: (self.scope, self.actor))

    def prepare(self, graph, current, who, mid, read, verify, *, volume):
        index, _, _ = editions.bridge.project(read(), mid, verify, volume=volume)
        head = current(who)
        engine = MagicMock(head=head)
        engine.build.return_value = engine.verify.return_value = dict(
            assets=len(index["assets"]), pages=1, passages=len(index["assets"]),
            visuals=0, online=["fulltext", "vector"])
        return engine, index

    def activate(self):
        result = editions.activate(self.store, None, self.raw, self.digest, self.seal,
                                   self.access, expected=self.generation, operator="reader")
        self.generation += 1
        return result

    def test_ambiguous_missing_and_mixed(self):
        ask = self.reader.search
        self.assertEqual(ask(query(dict(key="L1"))), dict(status="ambiguous"))
        for bad in (dict(FIRST, version="printing-2"), dict(SECOND, edition="r1"), dict(key="absent")):
            self.assertEqual(ask(query(GUIDE, bad)), dict(status="abstained"))
        result = ask(query(SECOND, FIRST))
        self.assertEqual([p["quote"] for p in result["evidence"]], ["L1: Green strip.", "L1: Blue strip."])
        direct = ask(query(GUIDE))
        self.assertEqual(len(direct["evidence"]), 1)
        linked = ask(query(GUIDE, follow=True))
        self.assertEqual([p["edition"] for p in linked["evidence"]], ["r3", "r2"])
        self.assertEqual(ask(query(FIRST, follow=True)), dict(status="abstained"))
        for bad in (dict(query(FIRST), subject="reader"), query({"key": "L1", "edition": "r2"}),
                    query(FIRST, SECOND, GUIDE, FIRST), query(FIRST, GUIDE, follow=True)):
            self.assertEqual(ask(bad), dict(status="withheld"))

    def test_original_bytes_and_authorization(self):
        for row in self.reader.search(query(FIRST, SECOND, GUIDE))["evidence"]:
            pdf, token = self.pdfs[row["sha256"]], row["locator"]
            self.assertEqual((row["page"], row["index"], row["label"]), (2, 1, "2"))
            for span, data, code in ((None, pdf, 200), ("bytes=17-30", pdf[17:31], 206),
                                     ("bytes=-10", pdf[-10:], 206), ("bytes=20-", pdf[20:], 206)):
                reply = self.reader.open(token, span)
                self.assertEqual((reply.status, b"".join(reply.body)), (code, data))
                self.assertEqual(reply.headers["Content-Length"], str(len(data)))
            for span in ("bytes=6-5", "bytes=3-6,9-11", "bytes=-0", "bytes=99999-"):
                self.assertEqual(self.reader.open(token, span).status, 416)
            for bad in (token[::-1], "https://example.invalid", "../other", "", None):
                self.assertEqual(self.reader.open(bad).status, 404)
            for actor in ("former", "limited", "unknown"):
                self.actor = actor
                reply = self.reader.open(token, "bytes=7-11")
                self.assertEqual((reply.status, list(reply.body)), (404, []))
            self.actor = "reader"

    def test_partial_access_and_rotation(self):
        self.actor = "former"
        token = self.reader.search(query(FIRST))["evidence"][0]["locator"]
        stream = self.reader.open(token).body
        second = list(self.pins)[1]
        self.access[second]["source"].remove("former")
        new = edition_reader.Reader(self.activate(), lambda: (self.scope, self.actor))
        with self.assertRaises(ValueError):
            next(stream)
        for client in (self.reader, new):
            self.assertEqual(client.open(token).status, 404)
            self.assertEqual(client.search(query(GUIDE, follow=True)), dict(status="withheld"))
            self.assertEqual(client.search(query(FIRST, SECOND)), dict(status="withheld"))
            self.assertEqual(client.search(query(dict(key="L1"))), dict(status="withheld"))
        self.assertEqual(new.search(query(FIRST))["status"], "verified")
        self.assertEqual(new.search(query(dict(SECOND, key="absent"))), dict(status="withheld"))
        self.actor = "limited"
        self.assertEqual(new.search(query(FIRST)), dict(status="withheld"))

    def test_wrong_scope_and_changed_session(self):
        token = self.reader.search(query(FIRST))["evidence"][0]["locator"]
        stream = self.reader.open(token).body
        self.scope = "other"
        self.assertEqual(self.reader.search(query(FIRST)), dict(status="withheld"))
        self.assertEqual(self.reader.open(token).status, 404)
        with self.assertRaises(ValueError):
            next(stream)

    def test_preflight_precedes_index_and_cas(self):
        old = self.store.read("EDITIONS#rig")
        self.loader.reset_mock()
        self.tokens.side_effect = ValueError("passage_token_limit")
        with self.assertRaisesRegex(ValueError, "passage_token_limit"):
            self.activate()
        self.loader.assert_not_called()
        self.assertEqual(self.store.read("EDITIONS#rig"), old)

    def test_wrong_engine_with_same_grants(self):
        token = self.reader.search(query(FIRST))["evidence"][0]["locator"]
        first, second, _ = self.pins
        with patch.dict(self.live.engines, {first: self.live.engines[second]}):
            self.assertEqual(self.reader.search(query(FIRST)), dict(status="withheld"))
            self.assertEqual(self.reader.open(token).status, 404)

    def test_stale_builder_cannot_replace_revocation(self):
        expected = self.generation
        original = self.store.cas
        winners = []

        def race(key, generation, value):
            if key == "EDITIONS#rig" and not winners:
                restricted = {mid: dict(read=["reader"], source=["reader"]) for mid in self.pins}
                with patch.object(self.store, "cas", original):
                    winner = editions.activate(self.store, None, self.raw, self.digest, self.seal,
                                               restricted, expected=expected, operator="reader")
                winners.append(winner)
            return original(key, generation, value)

        with patch.object(self.store, "cas", race), self.assertRaises(ValueError):
            self.activate()
        winner, = winners
        self.assertEqual(self.store.read("EDITIONS#rig"), winner.head)
        self.assertEqual(self.reader.search(query(FIRST)), dict(status="withheld"))
        latest = edition_reader.Reader(winner, lambda: ("rig", self.actor))
        self.assertEqual(latest.search(query(FIRST))["status"], "verified")
        self.actor = "former"
        self.assertEqual(latest.search(query(FIRST)), dict(status="withheld"))

    def test_lost_target_withholds_whole_reference_and_bytes(self):
        item = self.reader.search(query(SECOND))["evidence"][0]
        get = self.store.get

        def damaged(ref):
            data = get(ref)
            if ref["key"].startswith("source-blocks/") and ref["sha256"] == item["sha256"]:
                return data[:-1] + bytes([data[-1] ^ 1])
            return data

        with patch.object(self.store, "get", damaged):
            self.assertEqual(self.reader.search(query(GUIDE, follow=True)), dict(status="withheld"))
            self.assertEqual(self.reader.search(query(FIRST, SECOND)), dict(status="withheld"))
            reply = self.reader.open(item["locator"], "bytes=0-4")
            self.assertEqual((reply.status, list(reply.body)), (404, []))

    def test_replay_integrity_and_failed_rotation(self):
        old = self.store.read("EDITIONS#rig")
        self.assertEqual(editions.stage(self.store, self.raw, self.digest, self.pins), self.seal)
        with patch.object(self.store, "put", side_effect=AssertionError("repair")):
            with patch.object(source_blocks, "load", side_effect=ValueError), self.assertRaises(ValueError):
                self.activate()
        prepare = self.prepare

        def fail(*args, **kw):
            engine, index = prepare(*args, **kw)
            if index["edition"] == "r3":
                engine.build.side_effect = ValueError("failed last index")
            return engine, index

        self.loader.side_effect = fail
        with self.assertRaisesRegex(ValueError, "failed last index"):
            self.activate()
        self.assertEqual(self.store.read("EDITIONS#rig"), old)
        self.assertIsNone(self.store.read("HEAD#rig"))
        self.assertEqual(self.reader.search(query(SECOND))["status"], "verified")
