"""R01–R04/R07–R12/R17/R20/R61–R67. Public development checks only."""
from base64 import b64decode
from contextlib import closing
import os
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, handlers
from neat.local_client import ask, open_source
from tools.assets8a import portable
from . import pipeline as etl, release


class Slice(unittest.TestCase):
    def setUp(self):
        self.store = etl.Objects(self.enterContext(TemporaryDirectory()))
        self.rt = release.runtime(self.store)

    def build(self, run="first", edition="r1", expected=0, workers=1, e5=False):
        etl.plan(self.store, run, edition, expected, e5)
        refs = etl.work(self.store, run, workers)
        return etl.assemble(self.store, run, refs)

    def test_limits_before_workers(self):
        for run, edition, expected in (("a", "r3", 0), ("a", "r1", True), ("../a", "r1", 0)):
            with self.assertRaises(ValueError):
                etl.plan(self.store, run, edition, expected)
        plan = etl.plan(self.store, "a", "r1", 0)
        for n in (True, 0, 5):
            with self.assertRaises(ValueError):
                etl.work(self.store, "a", n)
        with self.assertRaises(ValueError):
            etl.plan(self.store, "a", "r2", 0)
        task = etl.tasks(self.store, plan)[0]
        self.assertLessEqual(len(core.canonical(task)), 2048)
        for bad in (dict(page=True), dict(page=0), dict(scope="other"), dict(stage="upload"),
                    dict(document="other"), dict(parent=plan)):
            with self.assertRaises(ValueError):
                etl.worker(task | bad, None, store=self.store)

    def test_partial_failure_retry_and_substitution(self):
        plan = etl.plan(self.store, "a", "r1", 0)
        event = etl.tasks(self.store, plan)[0]
        with patch("tools.assets8a.inventory.inventory", side_effect=RuntimeError("private")):
            with self.assertRaisesRegex(ValueError, "quarantined"):
                etl.worker(event, None, store=self.store)
        with self.assertRaises(ValueError):
            etl.assemble(self.store, "a", [])
        self.assertEqual(etl.incomplete(self.store, "a"), dict(missing=19, quarantined=1))
        one = etl.worker(event, None, store=self.store)
        self.assertEqual(etl.incomplete(self.store, "a"), dict(missing=19, quarantined=0))
        self.assertEqual(one, etl.worker(event, None, store=self.store))
        refs = etl.work(self.store, "a", 1)
        self.assertEqual(len(refs), 20)
        two = etl.plan(self.store, "b", "r2", 0)
        alien = etl.worker(etl.tasks(self.store, two)[0], None, store=self.store)
        for bad in (refs[1:], refs + [one], [alien] + refs[1:], [refs[1]] + refs[1:],
                    [dict(one, sha256="0"*64)] + refs[1:], refs[::-1]):
            with self.assertRaises(ValueError):
                etl.assemble(self.store, "a", bad)
            self.assertIsNone(self.store.read("HEAD#bench"))
        seal = etl.assemble(self.store, "a", refs)
        with patch("tools.assets8a.inventory.inventory", side_effect=AssertionError):
            self.assertEqual(etl.work(self.store, "a", 1), refs)
            self.assertEqual(seal, etl.assemble(self.store, "a", refs))
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("UPDATE objects SET body=? WHERE name=?", (b"changed", one["key"]))
        with self.assertRaises(ValueError):
            release.publish(self.rt, "a", seal["sha256"], 0)
        self.assertIsNone(self.store.read("HEAD#bench"))

    def test_parallel_parity_and_read_only_review(self):
        seal = self.build()
        before = self.store.path.read_bytes()
        report = release.review(self.rt, "first")
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertEqual(report["sha256"], seal["sha256"])
        self.assertEqual((report["pages"], report["ocr"], report["assets"], report["shards"]),
                         (10, 1, 13, 20))
        self.assertEqual((report["boxes"], report["vectors"], report["quarantined"]), (2, 0, 0))
        self.assertGreaterEqual(report["links"], 2)
        self.assertIsNone(self.store.read("HEAD#bench"))
        other = etl.Objects(self.enterContext(TemporaryDirectory()))
        etl.plan(other, "first", "r1", 0)
        twin = etl.assemble(other, "first", etl.work(other, "first", 2))
        self.assertEqual(self.store.get(seal), other.get(twin))
        for name in ("atlas", "guide", "plates"):
            root = core.decode(other.get(twin))
            doc = root["registry"][name]
            self.assertEqual(doc["catalog"]["checksum"], doc["source"]["sha256"])
            page = portable.load_page(other, doc["pointer"], scope="bench", original=doc["source"], page=1)
            self.assertEqual(page["page"]["index"], 0)
        self.assertEqual(page["assets"][0]["box"], [100, 110, 320, 210])

    def test_duplicate_worker_racing_failure(self):
        plan = etl.plan(self.store, "a", "r1", 0)
        task = etl.tasks(self.store, plan)[0]
        original = self.store.cas
        def race(pk, generation, row):
            if generation == 0:
                self.assertTrue(original(pk, 0, dict(generation=1, ref=None)))
            return original(pk, generation, row)
        with patch.object(self.store, "cas", side_effect=race):
            ref = etl.worker(task, None, store=self.store)
        self.assertEqual(ref, etl.worker(task, None, store=self.store))

    def test_graph_failure_rollback_and_revocation(self):
        a = self.build()
        with self.assertRaises(ValueError):
            release.publish(self.rt, "first", "0"*64, 0)
        with patch.object(self.rt.graph, "resolve", return_value=[]), self.assertRaises(ValueError):
            release.publish(self.rt, "first", a["sha256"], 0)
        self.assertIsNone(self.store.read("HEAD#bench"))
        release.publish(self.rt, "first", a["sha256"], 0)
        first = ask(self.rt, "latch service")
        self.assertEqual([n["via"] for n in first["path"]], ["DIRECT", "REFERENCES"])
        self.assertEqual([(p["document"], p["page"], p["label"]) for p in first["evidence"]],
                         [("guide", 1, "G-1"), ("atlas", 1, "S-1"), ("atlas", 2, "S-2")])
        old = first["evidence"][1]["link"]
        self.assertEqual(open_source(self.rt, old, who="limited")["statusCode"], 404)
        self.assertEqual(ask(self.rt, "F21A", edition="r2")["status"], "withheld")
        self.assertEqual(ask(self.rt, "F21A", who="outsider")["status"], "withheld")
        self.assertEqual(b64decode(open_source(self.rt, old, "bytes=0-4")["body"]), b"%PDF-")
        count = release.review(self.rt, "first", active=True)
        self.assertEqual(count["reopened"], count["evidence"])
        b = self.build("next", "r2", 1)
        release.publish(self.rt, "next", b["sha256"], 1)
        self.assertEqual(open_source(self.rt, old)["statusCode"], 404)
        second = ask(self.rt, "F21A")["evidence"]
        self.assertEqual([p["page"] for p in second], [2, 3])
        self.assertNotEqual(first["evidence"][1]["id"], second[0]["id"])
        release.publish(self.rt, "first", a["sha256"], 2, rollback=True)
        with self.assertRaises(ValueError):
            release.publish(self.rt, "next", b["sha256"], 1)
        self.assertEqual(open_source(self.rt, old)["statusCode"], 404)
        link = ask(self.rt, "F21A")["evidence"][0]["link"]
        self.assertEqual(open_source(self.rt, link)["statusCode"], 200)
        handlers.index(dict(expected=3, build=first["build"], access=dict(read=["reader"], source=[])),
                       None, runtime=self.rt)
        self.assertEqual(open_source(self.rt, link)["statusCode"], 404)
        self.assertNotIn("link", ask(self.rt, "F21A")["evidence"][0])
        with patch.object(self.store, "get", side_effect=AssertionError), self.assertRaises(ValueError):
            release.review(self.rt, "first", active=True)
        old = self.store.read("HEAD#bench")
        read = self.store.read
        def altered(key):
            if key == "HEAD#bench":
                return dict(old, access=dict(read=["reader"], source=["reader"]))
            return read(key)
        with patch.object(self.store, "read", side_effect=altered), self.assertRaises(ValueError):
            release.publish(self.rt, "next", b["sha256"], 4, rollback=True)
        self.assertEqual(old, read("HEAD#bench"))
        release.publish(self.rt, "next", b["sha256"], 4, rollback=True)
        self.assertNotIn("link", ask(self.rt, "F21A")["evidence"][0])

    @unittest.skipUnless(os.getenv("NEAT_RANK_TEST") == "1", "local pinned E5 required")
    def test_e5_shards(self):
        self.build(e5=True)
        report = release.review(self.rt, "first")
        self.assertEqual(report["shards"], 30)
        self.assertGreater(report["vectors"], 10)
        self.assertGreater(report["neighbors"], 0)
        self.assertLessEqual(report["neighbors"], report["evidence"])
