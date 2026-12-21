"""R03–R07. Opt in to a local Neo4j Community instance for traversal proof."""
from copy import deepcopy
from hashlib import sha256
import os
import unittest

from neat.graph import _plan


def identity(name):
    return sha256(name.encode()).hexdigest()


def example():
    def asset(key, kind, pages, target=None):
        row = {"id": identity(key), "key": key, "kind": kind,
               "parts": [{"id": identity(key + str(i)), "page": p}
                         for i, p in enumerate(pages)]}
        if target:
            row["see"] = target
        return row

    return {
        "scope": "theatre", "build": identity("theatre-v1"), "edition": "spring",
        "assets": [asset("silk sail", "definition", [1], "stage wing"),
                   asset("stage wing", "definition", [2], "C12(K)"),
                   asset("C12(K)", "figure", [4, 5])],
    }


class GraphContract(unittest.TestCase):
    def test_plan_binds_ordered_support_and_ticket_specific_grants(self):
        index, ticket = example(), identity("first")
        plan = _plan(index, ticket, ["viewer", "operator"])
        self.assertEqual(plan, _plan(index, ticket, ["operator", "viewer"]))
        pin, grants, rows, proof = plan
        self.assertEqual(pin["ticket"], ticket)
        self.assertEqual(len(grants), 2)
        self.assertNotIn("viewer", str(plan))
        other = _plan(index, identity("second"), ["operator", "viewer"])
        self.assertTrue(set(grants).isdisjoint(other[1]))
        self.assertNotEqual(proof, other[3])
        by_key = {row["key"]: row for row in rows}
        self.assertEqual(by_key["silk sail"]["via"], "SEE_ALSO")
        self.assertEqual(by_key["stage wing"]["via"], "REFERENCES")
        self.assertEqual(by_key["C12(K)"]["pages"], [4, 5])
        self.assertEqual(by_key["C12(K)"]["evidence"], [identity("C12(K)0"), identity("C12(K)1")])

    def test_invalid_links_fail_before_publication(self):
        for pos, target in ((0, "absent"), (1, "silk sail"), (2, "stage wing")):
            index = example()
            index["assets"][pos]["see"] = target
            with self.subTest(pos=pos), self.assertRaises(ValueError):
                _plan(index, identity("ticket"), ["reader"])

    def test_duplicate_assets_support_and_overlong_path(self):
        for fault in ("asset", "evidence", "depth", "order"):
            index = example()
            first, middle, end = index["assets"]
            if fault == "asset":
                first["key"] = middle["key"]
            elif fault == "evidence":
                end["parts"][1]["id"] = first["parts"][0]["id"]
            elif fault == "depth":
                index["assets"].append({"id": identity("new"), "key": "sail",
                                        "kind": "definition", "see": "silk sail",
                                        "parts": [{"id": identity("intro"), "page": 1}]})
            else:
                end["parts"].reverse()
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                _plan(index, identity("ticket"), ["reader"])


@unittest.skipUnless(os.getenv("NEAT_GRAPH_TEST") == "1", "requires real local Neo4j")
class GraphIntegration(unittest.TestCase):
    def test_pinned_authorized_paths_and_immutable_replay(self):
        from neat.connection import local_graph

        index, ticket = example(), identity("graph-test-1")
        pin = [index["scope"], index["build"], index["edition"], ticket]
        expected = [
            {"id": identity("silk sail"), "via": "DIRECT", "evidence": [identity("silk sail0")]},
            {"id": identity("stage wing"), "via": "SEE_ALSO", "evidence": [identity("stage wing0")]},
            {"id": identity("C12(K)"), "via": "REFERENCES",
             "evidence": [identity("C12(K)0"), identity("C12(K)1")]},
        ]
        with local_graph() as graph:
            for _ in range(2):
                graph.prepare(index, ticket, ["reader"])
                with graph.driver.session() as session:
                    counts = session.run("""
                        MATCH (n {ticket:$ticket})
                        OPTIONAL MATCH (n)-[r]->()
                        RETURN count(DISTINCT n) AS nodes, count(r) AS edges
                    """, ticket=ticket).single(strict=True)
                    self.assertEqual((counts["nodes"], counts["edges"]), (9, 10))
                self.assertEqual(graph.resolve(*pin, "reader", "silk sail"), expected)
                self.assertEqual(graph.resolve(*pin, "reader", "C12(K)"),
                                 [dict(expected[-1], via="DIRECT")])

            for i, bad in enumerate(("other", identity("other"), "winter", identity("wrong"))):
                wrong = pin.copy()
                wrong[i] = bad
                self.assertEqual(graph.resolve(*wrong, "reader", "silk sail"), [])
            self.assertEqual(graph.resolve(*pin, "other", "silk sail"), [])
            self.assertEqual(graph.resolve(*pin, "reader", "C12"), [])
            with self.assertRaises(ValueError):
                graph.prepare(index, ticket, ["other"])
            changed = deepcopy(index)
            changed["assets"][2]["parts"][1]["page"] = 7
            with self.assertRaises(ValueError):
                graph.prepare(changed, ticket, ["reader"])
            self.assertEqual(graph.resolve(*pin, "reader", "silk sail"), expected)
            revoked = identity("graph-test-revoked")
            graph.prepare(index, revoked, [])
            self.assertEqual(graph.resolve(*pin[:3], revoked, "reader", "silk sail"), [])
