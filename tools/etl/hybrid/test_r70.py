"""R70. Preserve equal votes, separate costs and keep qualified lookups total."""
from hashlib import sha256
import unittest
from unittest.mock import MagicMock, patch

from neat import core
from . import bridge, native
from .test_import import fixture


def project(doc):
    raw = core.canonical(doc)
    return bridge.project(raw, sha256(raw).hexdigest(), lambda m: m == doc)


class Integration(unittest.TestCase):
    def test_qualified_key_has_searchable_token(self):
        doc = fixture()
        doc["links"] = []
        doc["assets"][0]["key"] = "Ω-3"
        index, _, edges = project(doc)
        self.assertEqual(bridge.route(index, edges, "Ω-3"), ("direct", ["Ω-3"]))
        self.assertTrue(native.literal("Ω-3"))
        doc["assets"][0]["key"] = "++"
        with self.assertRaises(ValueError):
            project(doc)

    def test_clarify_three_never_truncate_four(self):
        doc = fixture()
        for n in (3, 4):
            key = f"A{n}"
            src = doc["assets"][0]["parts"][0]
            src["quote"] = src["quote"][:-1] + f" and {key}."
            doc["links"].append(dict(doc["links"][0], target=key, start=src["quote"].index(key)))
            p = dict(src, line=n+2, quote=f"Figure {key}: Panel.", occurrence=core.identify("panel", n))
            doc["assets"].append(dict(key=key, kind="figure", parts=[p]))
            index, _, edges = project(doc)
            self.assertEqual(len(edges), n+1)
            expected = ("ambiguous", ["A1", "A2", "A3"]) if n == 3 else ("abstained", [])
            self.assertEqual(bridge.route(index, edges, "switch"), expected)

    def test_equal_boundary_vote(self):
        votes = {str(i): 1/i for i in range(1, 11)}
        votes["9"] = votes["8"]
        assets = [dict(key="parent"+k, via="REFERENCES", target=k) for k in ("10", "9", "8")]
        found = native.graph_votes(votes, assets)
        self.assertEqual(set(found), {"parent8", "parent9"})
        self.assertEqual(found["parent8"], found["parent9"])

    def test_separate_fusion_cost_and_opt_in_vote(self):
        index, occurrences, _ = project(fixture())
        head = dict(scope="test", edition="r1", build=index["build"], generation=1,
                    access=dict(read=["reader"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        vectors = {eid: [1.] + [0.]*383 for eid in occurrences}
        engine = native.Native(MagicMock(), lambda who: head, head, index, vectors, occurrences)
        session = engine.driver.session.return_value.__enter__.return_value
        session.execute_read.side_effect = lambda fn, *args: fn(None, *args)
        with (patch.object(engine, "_schema"), patch.object(engine, "_eligible"),
              patch.object(native.embeddings, "query_vector"),
              patch.object(engine, "_lane", return_value={"A1": .95}),
              patch.object(native, "perf_counter", side_effect=range(20))):
            for options in ({}, {"graph_vote": True}):
                result = engine.compare("reader", "A2", edition="r1", generation=1, **options)
                self.assertEqual(result.ranks["hybrid"][0], "A2")
                self.assertEqual(result.scores["vector"], {"A1": .95})
                self.assertEqual("graph_vote" in result.ranks, bool(options))
                self.assertEqual(result.milliseconds["fusion"], 1000)
                self.assertEqual(result.milliseconds["hybrid"], 3000)
                if options:
                    self.assertEqual(result.milliseconds["graph_increment"], 1000)
                    self.assertEqual(result.milliseconds["graph_vote"], 4000)
