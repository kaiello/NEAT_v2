"""R29/R31. Frozen selector probes and an opt-in end-to-end graph sample."""
from collections import Counter
from contextlib import ExitStack
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests import invariants as inv, paraphrase_cases as probes


GENERATOR_SHA = "c94264913e76f9999ab1fbf1b2fa657a6df422b0a78aeb7b214f4bfdd0add8cf"
CASES_SHA = "1a64b5f36da5ddeb07b9a1db558acf0c18281ec7625f73eeefc434dd41393a81"
PROBES_SHA = "4a70dc5e9b5ec53f581200cab1fd04c14869f72350624cc4901305df862e840c"
RANK = os.getenv("NEAT_RANK_TEST") == "1"
GRAPH = os.getenv("NEAT_GRAPH_TEST") == "1"


def review_cases():
    return tuple(inv.Case(scope, family, q, (key,) if key else ())
                 for scope, family, rows in (("valve", "review", probes.VALVE_REVIEW),
                                             ("valve", "added", probes.VALVE_ADDED),
                                             ("pool", "pool", probes.POOL_CASES))
                 for q, key in rows)


def summary(items, misses):
    positive = {c.id for c in items if c.expected}
    negative = {c.id for c in items if not c.expected}
    if len(positive | negative) != len(items) or misses - positive - negative:
        raise AssertionError("invalid case IDs")
    return dict(positive=len(positive), supported=len(positive - misses),
                negative=len(negative), abstained=len(negative - misses),
                positive_misses=sorted(positive & misses), negative_misses=sorted(negative & misses))


def selectors(items, ranker):
    from tests.test_nlp import POOL

    inventories = dict(inv.projections(), pool=POOL)
    report = {}
    failed = []
    for lane, model in (("lexical", None), ("e5", ranker)):
        safety = inv.safety_score(model)
        report[lane] = {"safety": safety}
        if any(row["misses"] for row in safety.values()):
            failed.append(f"{lane}-safety")
        for group, rows in (("generated", items), ("probes", review_cases())):
            families = inv.score(rows, inventories, model)
            misses = {m for result in families.values() for m in result["misses"]}
            counts = summary(rows, misses)
            report[lane][group] = dict(counts, families=families)
            if (counts["negative_misses"] or (group == "probes" and misses)
                    or (lane == "e5" and counts["supported"] * 100 < counts["positive"] * 95)):
                failed.append(f"{lane}-{group}")
    print(json.dumps({"selectors": report}, sort_keys=True), flush=True)
    if failed:
        raise AssertionError(failed)


def graph_sample(items, ranker):
    from neat import demo, handlers
    from neat.connection import local_graph
    from neat.local_client import ask
    from neat.store import LocalStore
    from tests.relay_gate import Evidence, check

    # Select globally before grouping. Publish all four scopes to the same fresh graph.
    sample = items[::10]
    check(len(sample) == 48 and {c.scope for c in sample} == set(inv.MATRICES), "sample")
    report = {}
    with local_graph() as graph, ExitStack() as stack:
        scopes = {}
        for scope in inv.MATRICES:
            store = LocalStore(stack.enter_context(TemporaryDirectory()))
            rt = handlers.Runtime(store, scope, graph, "local", "local")
            demo.promote(rt, demo.build(rt, "r1"), 0, access={"read": ["reader"], "source": ["reader"]})
            scopes[scope] = rt, Evidence(rt)

        for lane, model in (("lexical", None), ("e5", ranker)):
            misses = set()
            links = 0
            for case in sample:
                rt, truth = scopes[case.scope]
                worker = replace(rt, ranker=model)
                got = ask(worker, case.question)
                if "evidence" in got:
                    check(got["status"] in ("verified", "sources", "candidates") and got["evidence"], case.id)
                    truth.verify(worker, got, case.id)
                    links += len(got["evidence"])
                    correct = bool(case.expected) and tuple(got["candidates"]) == case.expected
                else:
                    abstained = got == {"status": "abstained"}
                    check(abstained or (got["status"] == "ambiguous"
                          and set(got) == {"status", "candidates"}), case.id)
                    correct = abstained and not case.expected
                if not correct:
                    misses.add(case.id)
            report[lane] = dict(summary(sample, misses), links=links)
        for rt, truth in scopes.values():
            check(rt.store.read("HEAD#" + rt.scope) == truth.head, "ticket changed")
    print(json.dumps({"graph_sample": report}, sort_keys=True), flush=True)
    # Positive coverage is gated on the full inventory, not this small subsample.
    if any(r["negative_misses"] or not r["links"] for r in report.values()):
        raise AssertionError("negative leak or no verified links")


def fresh(mode):
    # Docling may already be loaded by discovery. Start ONNX first on Windows.
    subprocess.run([sys.executable, "-B", "-m", "tests.test_invariants", mode],
                   cwd=Path(__file__).resolve().parents[1], check=True, timeout=900)


class Invariants(unittest.TestCase):
    def test_safety_extension(self):
        rows = inv.safety_cases()
        self.assertEqual(inv.digest(rows), "f0824982dcc5cef45ebd12a40750de565d76bfe26335ae3a9a712382f08672fb")
        self.assertEqual(Counter(c.family for c in rows), dict(TABLE_PROP_NEG=40, NAV_SCOPE=20))
        self.assertEqual(len({c.id for c in rows}), len(rows))
        self.assertLessEqual(len(rows) + len(inv.cases()), 800)
        for row in inv.safety_score(None).values():
            self.assertEqual(row["misses"], [])

    def test_freeze(self):
        for module, expected in ((inv, GENERATOR_SHA), (probes, PROBES_SHA)):
            self.assertEqual(sha256(Path(module.__file__).read_bytes()).hexdigest(), expected)
        items = inv.cases()
        self.assertEqual(inv.digest(items), CASES_SHA)
        self.assertEqual(items, tuple(sorted(inv.cases())))
        self.assertEqual((len(items), sum(bool(c.expected) for c in items)), (475, 121))
        self.assertEqual(Counter(c.family for c in items),
                         dict(COUNT_NEG=133, COUNT_POS=49, UNIT_NEG=207, SCOPE=29, CURRENCY=57))
        self.assertEqual(probes.VALVE, probes.VALVE_REVIEW + probes.VALVE_ADDED)
        self.assertEqual(Counter(c.family for c in review_cases()), dict(review=31, added=4, pool=19))

    @unittest.skipUnless(RANK, "requires local E5")
    def test_selectors(self):
        fresh("selectors")

    @unittest.skipUnless(RANK and GRAPH, "requires local E5 and Neo4j")
    def test_graph_sample(self):
        fresh("graph")


class KitBoundaries(unittest.TestCase):
    def setUp(self):
        tools = Path(__file__).resolve().parents[1] / "tools"
        with patch.object(sys, "path", [str(tools), *sys.path]):
            import cold_replay
            import export_kit
        self.replay, self.kit = cold_replay, export_kit

    def test_archive_inventory_requires_exact_bytes_and_members(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for sub, name in (("debs", "sample.deb"), ("wheels", "sample.whl")):
                (root / sub).mkdir()
                (root / sub / name).write_bytes(b"sample")
            encoded = self.kit.sums({k: sha256(b"sample").hexdigest()
                                     for k in ("debs/sample.deb", "wheels/sample.whl")})
            (root / "SHA256SUMS").write_bytes(encoded)
            lock = sha256(encoded).hexdigest()
            self.assertEqual(len(self.kit.ingest_files(root, lock)), 3)
            with self.assertRaises(ValueError):
                self.kit.ingest_files(root, "a" * 64)
            (root / "debs/sample.deb").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                self.kit.ingest_files(root, lock)

    def test_partial_replay_never_substitutes_pilot_or_passes(self):
        rev = "a" * 40
        with TemporaryDirectory() as tmp:
            kit = Path(tmp) / rev
            kit.mkdir()
            (kit / "reader.zip").write_bytes(b"example")
            def local(cwd, *args, **env):
                if "rev-parse" in args:
                    return rev
                if "tools/package.py" in args:
                    (cwd / "out").mkdir(parents=True)
                    (cwd / "out/reader.zip").write_bytes(b"example")
                if "-c" in args and self.replay.PACKAGE_CHECKS in args:
                    self.assertEqual(env["REPLAY_SEARCH"], "c" * 64)
                    self.assertFalse(env["REPLAY_INGEST"])
                return ""

            receipt = dict(commit=rev, images={"search": "b" * 64}, ingest_lock=None)
            stats = {}
            with (patch.object(self.replay, "run", side_effect=local),
                  patch.object(self.replay, "verify", return_value=receipt),
                  patch.object(self.replay, "rebuild", return_value="c" * 64) as build,
                  patch.object(subprocess, "run")):
                self.replay.replay(kit, None, stats)
            build.assert_called_once()
            self.assertEqual(build.call_args.args[2], "search")
            self.assertFalse(stats["passed"])
            self.assertEqual(stats["stage"], "missing_ingest_inputs")
            self.assertEqual(stats["same_id"], {"search": False})


if __name__ == "__main__":
    if sys.argv[1:] in (["selectors"], ["graph"]):
        from neat.rank import scorer

        if not RANK or (sys.argv[1] == "graph" and not GRAPH):
            raise SystemExit("missing local test opt-in")
        gate = graph_sample if sys.argv[1] == "graph" else selectors
        gate(inv.cases(), scorer())
    else:
        unittest.main()
