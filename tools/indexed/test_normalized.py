"""R71. Offline controls for typed routes and independently reopened originals."""
from copy import deepcopy
from hashlib import sha256
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock

from neat import core
from tools.etl.hybrid import bridge
from tools.etl.hybrid.test_import import fixture
from .normalized import Adapter


class Normalized(unittest.TestCase):
    def setUp(self):
        doc = fixture()
        self.pdf = b"%PDF-1.4\nsynthetic store double"
        doc["source"]["sha256"] = sha256(self.pdf).hexdigest()
        raw = core.canonical(doc)
        digest = sha256(raw).hexdigest()
        self.verify = Mock(side_effect=lambda m: m == doc)
        index, _, edges = bridge.project(raw, digest, self.verify)
        head = dict(scope="test", edition="r1", generation=1, build=index["build"],
                    access=dict(read=["reader", "limited"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        self.active = deepcopy(head)
        engine = SimpleNamespace(head=head, current=lambda who: deepcopy(self.active),
                                 driver=MagicMock(), edges=edges, _eligible=Mock())
        session = engine.driver.session.return_value.__enter__.return_value
        session.execute_read.side_effect = lambda fn, *args: fn(object(), *args)
        self.original = Mock(return_value=(deepcopy(doc["source"]), self.pdf))
        self.adapter = Adapter(engine, digest, lambda: raw, self.verify, self.original)
        self.index = index
        self.eid = index["assets"][2]["parts"][0]["id"]
        self.params = dict(edition="r1", generation="1", build=index["build"], document="book", page="1")

    def test_routes_use_printed_order_and_graph_grant(self):
        route = lambda key: self.adapter.path("reader", self.index, key)
        self.assertEqual(route("switch"), ("ambiguous", ["A1", "A2"], []))
        self.assertEqual(route("A9"), ("abstained", [], []))
        _, detent, red, blue = self.index["assets"]
        self.assertNotEqual(self.eid, blue["parts"][0]["id"])
        self.assertEqual(route("detent"), ("redirect", ["detent", "A1"], [
            dict(id=detent["id"], via="DIRECT", evidence=[detent["parts"][0]["id"]]),
            dict(id=red["id"], via="REDIRECT", evidence=[self.eid])]))
        self.adapter.engine._eligible.side_effect = ValueError
        with self.assertRaises(ValueError):
            route("A1")

    def test_reopen_rechecks_source_and_projection(self):
        reopen = lambda **changes: self.adapter.reopen("reader", self.eid, dict(self.params, **changes))
        self.assertEqual(reopen(), (self.pdf, self.active))
        self.original.assert_called_with("reader", self.index["sources"]["book"])
        for change in (dict(generation="2"), dict(edition="r2"), dict(page="2"),
                       dict(document="other"), dict(build="f"*64)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                reopen(**change)
        ref = self.index["sources"]["book"]
        for actual in ((dict(ref, version="v2"), self.pdf), (ref, self.pdf + b"changed")):
            self.original.return_value = actual
            with self.assertRaises(ValueError):
                reopen()
        self.original.return_value = (ref, self.pdf)
        self.verify.side_effect = lambda m: False
        with self.assertRaises(ValueError):
            reopen()

    def test_active_head_before_and_after_io(self):
        for who in ("unknown", "limited"):
            with self.assertRaises(ValueError):
                self.adapter.reopen(who, self.eid, self.params)
        self.original.assert_not_called()

        def replace(who, ref):
            self.active["generation"] += 1
            return ref, self.pdf

        self.original.side_effect = replace
        with self.assertRaises(ValueError):
            self.adapter.reopen("reader", self.eid, self.params)
        with self.assertRaises(ValueError):
            self.adapter.snapshot("reader")
