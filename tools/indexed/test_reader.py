"""R71. Handler-level controls. A trusted server configures indexed delivery."""
from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import Mock, patch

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
        self.engine.nominate.return_value = ["A2"]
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
        self.engine.nominate.assert_called_once_with("reader", question, edition="r1", generation=1)
        self.assertEqual(result["candidates"], ["A2"])
        link = result["evidence"][0]["link"]
        self.adapter.reopen.return_value = (b"original", self.head)
        self.assertEqual(open_source(self.rt, link, "bytes=0-2")["statusCode"], 206)
        self.engine.nominate.return_value = ["A1"]
        self.assertEqual(ask(self.rt, question), dict(status="abstained"))
        self.adapter.current.return_value["generation"] = 2
        self.assertEqual(open_source(self.rt, link)["statusCode"], 404)

    def test_grant_and_pins_precede_discovery(self):
        for kw in (dict(generation=2), dict(edition="r2"), dict(who="limited"), dict(who="absent")):
            self.assertEqual(ask(self.rt, "A2", **kw), dict(status="withheld"))
        self.assertEqual(ask(replace(self.rt, scope="other"), "A2"), dict(status="withheld"))
        self.assertEqual(ask(self.rt, "A2", indexed=True), dict(status="invalid"))
        self.engine.nominate.assert_not_called()

    def test_mismatch_after_ranking(self):
        def switch(*args, **kwargs):
            self.adapter.current.return_value["generation"] = 2
            return self.engine.nominate.return_value

        self.engine.nominate.side_effect = switch
        self.assertEqual(ask(self.rt, "A2"), dict(status="withheld"))
        self.adapter.path.assert_not_called()

    def test_qualified_occurrence_must_match_the_segment(self):
        row, = self.engine.rows.values()
        row["occurrence"] = "e"*64
        self.assertEqual(ask(self.rt, "A2"), dict(status="withheld"))

    def test_normalized_table_without_reviewed_cells(self):
        item = dict(key="T2", kind="table", document="book", id="s"*64, parts=[
            dict(page=1, id="header", quote="Table T2: Tool kit."),
            dict(page=1, id="row", quote="Pins 3")])
        self.engine.inventory.assets.append(item)
        self.engine.nominate.return_value = ["T2"]
        self.assertEqual(ask(self.rt, "How many pins in T2?"), dict(status="abstained"))

    def test_same_count_requires_a_reviewed_source_bound_pair(self):
        table = dict(key="T3", kind="table", id="t"*64, document="manual", parts=[
            dict(page=1, id="caption", quote="Table T3: Spares."),
            dict(page=1, id="row", quote="Washers 7")])
        idx = dict(assets=[table], sources=dict(manual=dict(version="r5", sha256="d"*64)))
        self.adapter.snapshot.return_value = idx
        self.engine.inventory.assets = [table]
        self.engine.nominate.return_value = ["T3"]
        self.adapter.path.return_value = ("direct", ["T3"], [
            dict(id=table["id"], via="DIRECT", evidence=["caption", "row"])])
        for i, part in enumerate(table["parts"], 1):
            part.update(line=i, method="native", document="manual")
            record = dict(part, evidence=part["id"], asset=table["id"], key="T3", kind="table",
                          version="r5", source_sha256="d"*64)
            self.engine.rows[self.head["ticket"] + ":" + part["id"]] = record
        for cells, expected in ((None, "abstained"), (["Rings", "7"], "abstained"),
                                (["Washers", "8"], "abstained"), (["Washers", "7"], "sources")):
            record["cells"] = cells
            self.assertEqual(ask(self.rt, "How many washers in T3?")["status"], expected)

    def test_only_fully_reviewed_table_details_can_clarify(self):
        rt = replace(self.rt, indexed=replace(self.rt.indexed, clarification="v1"))
        source = dict(version="r5", sha256="d"*64)
        tables, paths, rows = [], {}, {}
        for key in ("T3", "T4", "T5"):
            aid = core.identify("asset", self.head["build"], "manual", key, "table")
            parts = [dict(page=1, id=key + str(i), quote=q, line=i, method="native", document="manual")
                     for i, q in enumerate((f"Table {key}: Spares.", "Washers 7"), 1)]
            tables.append(dict(key=key, id=aid, kind="table", document="manual", parts=parts))
            paths[key] = ("direct", [key], [dict(id=aid, evidence=[p["id"] for p in parts])])
            for part in parts:
                row = dict(part, evidence=part["id"], asset=aid, key=key, kind="table",
                           version=source["version"], source_sha256=source["sha256"])
                self.engine.rows[self.head["ticket"] + ":" + part["id"]] = row
            row["cells"] = ["Washers", "7"]
            rows[key] = row
        self.adapter.snapshot.return_value = dict(assets=tables, sources=dict(manual=source))
        self.engine.inventory.assets = tables
        self.engine.nominate.return_value = ["T4", "T5", "T3"]
        self.adapter.path.side_effect = lambda who, index, key: paths[key]
        question = "How many washers in the table?"
        self.assertEqual(ask(rt, question), dict(status="ambiguous", clarification=True,
                         prompt="Please specify the full identifier or qualified name.",
                         options=[dict(id=t["id"], kind="table") for t in tables]))
        for cells in (None, ["Washers", "8"]):
            with patch.dict(rows["T5"], cells=cells):
                self.assertEqual(ask(rt, "How many washers in T5?"), dict(status="abstained"))
                self.assertEqual(ask(rt, question), dict(status="abstained"))

    def test_suggestion_cannot_answer_a_redirect(self):
        self.engine.nominate.return_value = ["switch"]
        for decision, keys in (("direct", ["switch"]), ("ambiguous", ["A1", "A2"])):
            self.adapter.path.return_value = (decision, keys, [])
            self.assertEqual(ask(self.rt, "Which figure does switch point to?"), dict(status="abstained"))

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


class Ranking(unittest.TestCase):
    def test_only_active_text_lanes_before_voting(self):
        from unittest.mock import MagicMock, patch
        from tools.etl.hybrid import native

        index, occ, edges = project(fixture())
        active = dict(scope="test", edition="r1", generation=1, build=index["build"],
                      access=dict(read=["reader"], source=["reader"]))
        active["ticket"] = core.identify("ticket", active)
        engine = native.Native(MagicMock(), lambda _: deepcopy(active), active, index,
                               {key: [1.] + [0.]*383 for key in occ}, occ, edges=edges)
        session = engine.driver.session.return_value.__enter__.return_value
        session.execute_read.side_effect = lambda f, *args: f(None, *args)
        order = []

        def lane(tx, name, value):
            order.append(name)
            return {"A2": .9} if name == "vector" else {"detent": 1.}

        with (patch.object(engine, "_schema"), patch.object(engine, "_lane", lane),
              patch.object(engine, "_eligible", side_effect=lambda tx, who: order.append("grant")),
              patch.object(native.embeddings, "query_vector", return_value=[]),
              patch.object(native.intent, "fuse", side_effect=AssertionError("unexpected baseline"))):
            keys = engine.nominate("reader", "A1", edition="r1", generation=1)
            self.assertEqual(keys[0], "A1")
            self.assertEqual(set(keys), {"detent", "A1", "A2"})
            self.assertEqual(order, ["grant", "fulltext", "vector"])
            active["generation"] = 2
            with self.assertRaises(ValueError):
                engine.nominate("reader", "A1", edition="r1", generation=1)
            self.assertEqual(len(order), 3)
