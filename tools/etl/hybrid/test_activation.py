"""R04/R07/R11/R42/R70. Native release rehearsal on synthetic originals only."""
from base64 import b64decode
from hashlib import sha256
import logging
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, handlers
from neat.local_client import ask, open_source
from tools.etl import embeddings, pipeline as etl, release
from tools.etl.__main__ import _ingest
from . import bench, native, qualified, standalone


@unittest.skipUnless(os.getenv("NEAT_RANK_TEST") == "1" and os.getenv("NEAT_NEO4J_ARCHIVE"),
                     "pinned local E5 and disposable Linux Neo4j archive required")
class Activation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        logger = logging.getLogger("neo4j")
        cls.addClassCleanup(logger.setLevel, logger.level)
        logger.setLevel(logging.ERROR)
        embeddings.initialize()
        cls.graph = cls.enterClassContext(standalone.sandbox())

    def test_indexes_before_one_head_write_and_failed_replacement(self):
        store = etl.Objects(self.enterContext(TemporaryDirectory()))
        rt = release.runtime(store, self.graph)
        a = _ingest(store, "a", "r1", 0, 2, True)
        b = _ingest(store, "b", "r2", 1, 2, True)
        pk = "HEAD#bench"
        events = []
        cas = store.cas
        eligible = native.Native._eligible

        def observe_cas(key, expected, value):
            if key == pk:
                events.append(("activate", value["ticket"]))
            return cas(key, expected, value)

        def observe_check(engine, tx, who):
            eligible(engine, tx, who)
            events.append(("checked", engine.head["ticket"]))

        with self.graph.driver.session() as session:
            session_type = type(session)
        run = session_type.run

        def failed_ddl(session, query, *args, **kwargs):
            if "CREATE VECTOR INDEX" in str(query):
                raise RuntimeError("injected DDL failure")
            return run(session, query, *args, **kwargs)

        with patch.object(store, "cas", side_effect=observe_cas):
            with patch.object(session_type, "run", failed_ddl), self.assertRaisesRegex(RuntimeError, "DDL"):
                release.publish(rt, "a", a["sha256"], 0)
            self.assertIsNone(store.read(pk))
            self.assertEqual(events, [])
            with patch.object(native.Native, "_eligible", observe_check):
                release.publish(rt, "a", a["sha256"], 0)
            old = store.read(pk)
            self.assertEqual(events, [("checked", old["ticket"]), ("activate", old["ticket"])])
            engine = bench.stage(rt, "a")
            self.assertEqual(engine.verify()["online"], ["fulltext", "vector"])
            pins = dict(edition="r1", generation=1)
            table = [r for r in engine.rows.values() if r["key"] == "T7"]
            self.assertEqual([r["role"] for r in table], ["caption", "row", "row"])
            self.assertEqual({r["header"] for r in table}, {table[0]["evidence"]})
            self.assertEqual(len({r["occurrence"] for r in table}), 1)
            with patch.object(native.Native, "_write", side_effect=AssertionError("active index write")):
                self.assertEqual(engine.build(), engine.verify())
            result = bench.retrieve(rt, engine, "reader", "latch service", **pins)
            link = result["evidence"][-1]["link"]
            self.assertEqual(b64decode(open_source(rt, link)["body"]), etl._fixture("r1")["atlas"][0])
            events.clear()
            with patch.object(native.Native, "_eligible", side_effect=ValueError), self.assertRaises(ValueError):
                release.publish(rt, "b", b["sha256"], 1)
            self.assertEqual(store.read(pk), old)
            self.assertEqual(events, [])
            self.assertEqual(bench.retrieve(rt, engine, "reader", "latch service", **pins), result)
            release.publish(rt, "b", b["sha256"], 1)
            self.assertEqual(open_source(rt, link)["statusCode"], 404)
            with self.assertRaises(ValueError):
                engine.compare("reader", "T7", **pins)
            self.assertEqual([p["page"] for p in ask(rt, "F21A")["evidence"]], [2, 3])
            release.publish(rt, "a", a["sha256"], 2, rollback=True)
            again = bench.stage(rt, "a")
            self.assertNotEqual(again.text, engine.text)
            self.assertEqual(again.verify()["passages"], 17)
            self.assertEqual(again.head["generation"], 3)
            self.assertEqual(open_source(rt, link)["statusCode"], 404)
            handlers.index(dict(expected=3, build=again.head["build"], access=dict(read=[], source=[])),
                           None, runtime=rt)
            with self.assertRaises(ValueError):
                again.verify()

    def test_normalized_original_routes(self):
        from neat.fixtures import _draw
        from tools.assets8a.inventory import inventory

        documents = {}
        for name, lines in (("book", ["wheel: See T4.", "rim: See Also F5 and T4."]),
                            ("plates", ["Table T4: Parts.", "Clips 5", "Shims 4", "Figure F5: Rim."])):
            raw = _draw([("L-6", lines)])
            doc = inventory(raw, "press", "r1", name, "rev1")
            page, = doc["pages"]
            self.assertEqual([p["text"] for p in page["lines"]], ["Page L-6", *lines])
            ref = dict(key=f"sources/press/r1/{name}.pdf", version="rev1", sha256=sha256(raw).hexdigest())
            documents[name] = dict(source=ref, pages=1, assets=[])
            parts = []
            for i, line in enumerate(lines, 2):
                parts.append(dict(page=1, line=i, label=page["label"], method=page["method"], quote=line,
                                  role="passage", occurrence=None, region=None))
            if name == "book":
                documents[name]["assets"] = [dict(key="wheel", kind="definition", parts=parts[:1]),
                                              dict(key="rim", kind="text", parts=parts[1:])]
            else:
                table, figure = doc["assets"]
                for i, part in enumerate(parts):
                    part.update(role="row" if i in (1, 2) else "caption",
                                occurrence=(figure if i == 3 else table)["id"])
                documents[name]["assets"] = [dict(key="T4", kind="table", parts=parts[:3]),
                                              dict(key="F5", kind="figure", parts=parts[3:])]
        links = [dict(source="wheel", part=0, start=11, target="T4", relation="redirect"),
                 dict(source="rim", part=0, start=14, target="F5", relation="see_also"),
                 dict(source="rim", part=0, start=21, target="T4", relation="see_also")]
        bundle = dict(schema="qualified/v2", scope="press", edition="r1", documents=documents, links=links)
        raw = core.canonical(bundle)
        digest = sha256(raw).hexdigest()
        head = dict(scope="press", edition="r1", generation=1, build=core.identify("qualified/v2", digest),
                    access=dict(read=["reader"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        engine, index = qualified.load(self.graph, lambda _: head.copy(), "reader", digest, lambda: raw,
                                       lambda doc: doc == bundle)
        self.assertEqual(engine.build()["passages"], 6)
        pins = dict(edition="r1", generation=1)
        self.assertEqual(qualified.resolve(engine, index, "reader", "wheel", **pins),
                         ("redirect", ["wheel", "T4"]))
        self.assertEqual(qualified.resolve(engine, index, "reader", "rim", **pins),
                         ("ambiguous", ["F5", "T4"]))
        rows = [p for p in engine.rows.values() if p["key"] == "T4"]
        self.assertEqual([p["role"] for p in rows], ["caption", "row", "row"])
        self.assertEqual(len({p["occurrence"] for p in rows}), 1)
        self.assertEqual(len({p["evidence"] for p in rows}), 3)
