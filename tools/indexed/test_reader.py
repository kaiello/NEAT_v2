"""R71. Handler-level controls. A trusted server configures indexed delivery."""
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from neat import core, handlers
from neat.local_client import ask, open_source
from tools.etl.hybrid.test_import import fixture, project


class Handler(unittest.TestCase):
    def setUp(self):
        from .reader import Reader

        index, occ, edges = project(fixture())
        self.head = dict(scope="test", edition="r1", generation=1, build=index["build"],
                         access=dict(read=["reader", "limited"], source=["reader"]))
        self.head["ticket"] = core.identify("ticket", self.head)
        self.adapter = Mock()
        self.adapter.current.return_value = deepcopy(self.head)
        self.adapter.snapshot.return_value = index
        self.engine = self.adapter.engine
        self.engine.head = self.head
        self.engine.edges = edges
        self.engine.inventory.assets = index["assets"]
        self.engine.compare.return_value = SimpleNamespace(ranks={"hybrid": ["A2"]})
        blue = index["assets"][-1]
        part, = blue["parts"]
        self.engine.rows = {self.head["ticket"] + ":" + part["id"]: dict(
            evidence=part["id"], kind="figure", asset=blue["id"], key="A2", occurrence=occ[part["id"]],
            document="book", quote=part["quote"], page=1, line=4, method="native", version="v1",
            source_sha256="1"*64)}
        self.adapter.path.return_value = ("direct", ["A2"], [
            dict(id=blue["id"], via="DIRECT", evidence=[part["id"]])])
        self.rt = handlers.Runtime(None, "test", None, "local", "local", indexed=Reader(self.adapter))

    def test_indexed_keys_feed_handler_and_source(self):
        question = "Show the blue figure"
        result = ask(self.rt, question)
        self.assertEqual(result["status"], "sources")
        self.engine.compare.assert_called_once_with("reader", question, edition="r1", generation=1)
        self.assertEqual(result["candidates"], ["A2"])
        link = result["evidence"][0]["link"]
        self.adapter.reopen.return_value = (b"original", self.head)
        self.assertEqual(open_source(self.rt, link, "bytes=0-2")["statusCode"], 206)
        self.engine.compare.return_value.ranks["hybrid"] = ["A1"]
        self.assertEqual(ask(self.rt, question), dict(status="abstained"))
        self.adapter.current.return_value["generation"] = 2
        self.assertEqual(open_source(self.rt, link)["statusCode"], 404)

    def test_grant_and_pins_precede_discovery(self):
        for kw in (dict(generation=2), dict(edition="r2"), dict(who="limited"), dict(who="absent")):
            self.assertEqual(ask(self.rt, "A2", **kw), dict(status="withheld"))
        self.assertEqual(ask(replace(self.rt, scope="other"), "A2"), dict(status="withheld"))
        self.assertEqual(ask(self.rt, "A2", indexed=True), dict(status="invalid"))
        self.engine.compare.assert_not_called()

    def test_mismatch_after_ranking(self):
        def switch(*args, **kwargs):
            self.adapter.current.return_value["generation"] = 2
            return self.engine.compare.return_value

        self.engine.compare.side_effect = switch
        self.assertEqual(ask(self.rt, "A2"), dict(status="withheld"))
        self.adapter.path.assert_not_called()

    def test_wrong_graph_or_row(self):
        row, = self.engine.rows.values()
        row["page"] = 2
        self.assertEqual(ask(self.rt, "A2"), dict(status="withheld"))
        row["page"] = 1
        self.adapter.path.return_value[2][0]["id"] = "0"*64
        self.assertEqual(ask(self.rt, "A2"), dict(status="withheld"))

    def test_redirect_destination_counts_against_budget(self):
        _, keys, path = self.adapter.path.return_value
        blue = self.adapter.snapshot.return_value["assets"][-1]
        extra = dict(key="third", kind="text", document="book", id="e"*64,
                     parts=[dict(id=str(i), quote="Long excerpt.", page=1) for i in range(96)])
        self.engine.inventory.assets.append(extra)
        path.append(dict(id=extra["id"], via="REDIRECT", evidence=[p["id"] for p in extra["parts"]]))
        self.adapter.path.return_value = ("redirect", keys + ["third"], path)
        self.assertEqual(ask(self.rt, blue["key"]), dict(status="abstained"))
