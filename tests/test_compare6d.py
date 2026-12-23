"""R53. The public comparison never needs a provider or a graph in these tests."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools"), *sys.path]):
    import compare6d as compare


COMMIT = "a" * 40
FIRST = dict(key="sail note", document="handbook", kind="text",
             parts=[dict(quote="See Figure Z21.", page=1)], see="Z21")
SECOND = dict(key="Z21", document="plates", kind="figure",
              parts=[dict(quote="Figure Z21: Sail.", page=3),
                     dict(quote="Figure Z21 (continued): Mast.", page=4)])
INDEX = {"assets": [FIRST, SECOND]}
CHOICES = tuple(SimpleNamespace(key=a["key"], part=0, passage=a["parts"][0]["quote"])
                for a in INDEX["assets"])
PARTS = (("sail note", 0), ("Z21", 0), ("Z21", 1))


class Comparison(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("socket.create_connection", side_effect=AssertionError("network")))
        self.temp = Path(self.enterContext(TemporaryDirectory()))
        self.home = self.temp / "comparison"
        self.enterContext(patch.object(compare, "HOME", self.home))
        self.select = self.enterContext(patch.object(compare.selector, "select"))
        self.graph = self.enterContext(patch.object(compare, "local_graph",
                                                     side_effect=AssertionError("graph")))

    def test_explicit_live_only_exact_commit_no_external_inputs(self):
        for args in ([], ["--commit", COMMIT], ["--commit", COMMIT, "--live", "--pack", "other"],
                     ["--commit", COMMIT[:8], "--live"], ["--commit", COMMIT, "--liv"]):
            with self.assertRaises(ValueError):
                compare.arguments(args)
        self.assertEqual(compare.arguments(["--commit", COMMIT, "--live"]), COMMIT)
        with patch.object(compare.kit, "revision", return_value="b" * 40):
            with self.assertRaises(ValueError):
                compare.preflight(COMMIT)
        self.assertFalse(self.home.exists())
        self.select.assert_not_called()

    def test_frozen_public_bytes_changed_blocks(self):
        compare.fixture()
        with patch.object(compare.kit, "digest", return_value="0" * 64):
            with self.assertRaises(ValueError):
                compare.fixture()
        self.select.assert_not_called()

    def test_failed_public_gate_blocks_before_reservation_or_model(self):
        with patch.object(compare.kit, "revision", return_value=COMMIT), \
                patch.object(compare.gate, "preflight") as check, \
                patch.object(compare.gate, "public_receipt", side_effect=ValueError) as receipt, \
                patch.object(compare.rank, "scorer") as scorer:
            with self.assertRaises(ValueError):
                compare.run(COMMIT, "synthetic", compare.blank())
            check.assert_called_once_with({}, COMMIT)
            receipt.assert_called_once_with(COMMIT)
            scorer.assert_not_called()
        self.assertFalse(self.home.exists())
        self.graph.assert_not_called()
        self.select.assert_not_called()

    def test_immutable_progress_no_second_run(self):
        compare.reserve()
        compare.save("progress-01", {"n": 1})
        with self.assertRaises(FileExistsError):
            compare.save("progress-01", {"n": 2})
        with self.assertRaises(FileExistsError):
            compare.reserve()
        self.assertEqual(json.loads((self.home / "progress-01.json").read_bytes()), {"n": 1})

    def test_candidate_uses_only_a_verified_part_with_deduplicated_path(self):
        rows, mapping = compare.candidates(CHOICES, [(FIRST, SECOND), (SECOND,)])
        self.assertEqual(len(mapping), 2)
        self.assertEqual(list(mapping), [row["id"] for row in rows])
        for row in rows:
            self.assertRegex(row["id"], r"^[a-f0-9]{16}$")
            self.assertEqual(set(row), {"id", "passage"})
            self.assertLessEqual(len(row["passage"]), 640)
        self.assertIn("plates", rows[0]["passage"])
        self.assertIn("Figure Z21 (continued): Mast.", rows[0]["passage"])
        self.assertEqual(mapping[rows[0]["id"]].part, 0)
        self.assertEqual(compare.resolve("support", list(mapping), mapping),
                         compare.Pick("support", ("sail note", "Z21"), PARTS))
        for mode, ids in (("support", ["unknown"]), ("ambiguous", [rows[0]["id"]] * 2),
                          ("support", []), ("abstain", list(mapping))):
            with self.assertRaises(ValueError):
                compare.resolve(mode, ids, mapping)
        for fake in (SimpleNamespace(key="sail note", part=1, passage="See Figure Z21."),
                     SimpleNamespace(key="sail note", part=0, passage="Other text")):
            with self.assertRaises(ValueError):
                compare.candidates((fake,), [(FIRST, SECOND)])

    def test_every_public_route_fits_without_cropping(self):
        dev = compare.fixture()
        root = self.temp / "sample"
        dev.pack(root)
        pins = {}
        manifest, _, cases = compare.verify.read_pack(root, inputs=pins)
        self.assertEqual(pins, compare.PINS)
        self.assertEqual(cases, dev.CASES)
        assets = {a["key"]: dict(a, document=doc,
                                parts=[dict(p, page=p["index"] + 1) for p in a["parts"]])
                  for doc, item in manifest["documents"].items() for a in item["assets"]}
        for key, part, text in compare.evidence.passages(list(assets.values())):
            chain = [assets[key]]
            while "see" in chain[-1]:
                chain.append(assets[chain[-1]["see"]])
            choice = SimpleNamespace(key=key, part=part, passage=text)
            rows, _ = compare.candidates((choice,), [chain])
            passage = rows[0]["passage"]
            self.assertLessEqual(len(passage), 640)
            for asset in chain:
                for part in asset["parts"]:
                    self.assertIn(part["quote"], passage)
        oversized = dict(SECOND, parts=[*SECOND["parts"], dict(quote="x" * 641, page=5)])
        with self.assertRaises(ValueError):
            compare.candidates(CHOICES[:1], [(FIRST, oversized)])

    def test_hybrid_demands_ordered_agreement_no_fallback_credit(self):
        p = compare.Pick("support", ("sail note", "Z21"), PARTS)
        q = compare.Pick("support", ("Z21", "sail note"), PARTS)
        self.assertEqual(compare.hybrid(p, p), p)
        self.assertEqual(compare.hybrid(p, q), compare.Pick("abstain"))
        self.assertEqual(compare.hybrid(p, compare.Pick("invalid")), compare.Pick("invalid"))
        tie = compare.Pick("ambiguous", ("sail note", "Z21"))
        self.assertEqual(compare.hybrid(tie, compare.Pick("ambiguous", tie.keys[::-1])), tie)
        self.assertEqual(compare.hybrid(tie, p), compare.Pick("abstain"))

    def test_extra_and_partial_evidence_and_wrong_order_are_misses(self):
        expected = dict(mode="support", expected=["sail note", "Z21"])
        hits = compare.counts()
        for keys, parts in ((("sail note", "Z21"), PARTS), (("Z21", "sail note"), PARTS),
                            (("sail note", "Z21"), PARTS[:1]),
                            (("sail note", "Z21"), (*PARTS, ("other", 0)))):
            compare.score(hits, compare.Pick("support", keys, parts), expected, list(PARTS))
        compare.score(hits, compare.Pick("invalid"), dict(mode="abstain", expected=[]), [])
        self.assertEqual((hits["complete"], hits["exact"], hits["extra_parts"]), (1, 1, 1))
        self.assertEqual((hits["abstained"], hits["invalid"], hits["wrong_support"]), (0, 1, 3))

    def test_hit_miss_and_output_prices(self):
        self.assertEqual(compare.price(1_000_000, 1_000_000, 500_000),
                         dict(low_usd=0.6765, high_usd=1.353))

    def setup_trial(self):
        self.rt = SimpleNamespace(ranker=Mock())
        self.pin = dict(generation=1)
        self.current = self.enterContext(patch.object(compare.query, "current", return_value=self.pin))
        self.snapshot = self.enterContext(patch.object(compare.query, "snapshot", return_value=(INDEX, {})))
        self.paths = self.enterContext(patch.object(compare.query, "authorized_path",
            side_effect=lambda *args: ([], [FIRST, SECOND] if args[-1] == "sail note" else [SECOND])))
        self.pool = SimpleNamespace(choices=CHOICES, overflow=False)
        self.retrieve = self.enterContext(patch.object(compare.evidence, "retrieve", return_value=self.pool))
        self.decide = self.enterContext(patch.object(compare.evidence, "decide",
                                                    return_value=("sources", [("sail note", "reference")])))
        self.stats = compare.blank()

    def trial(self):
        return compare.trial(self.rt, self.pin, INDEX, "Find the sail note.", "synthetic", self.stats)

    def test_once_same_authorized_candidates_no_answers_or_scores(self):
        self.setup_trial()

        def proposal(question, rows, ledger, token):
            self.assertEqual([set(r) for r in rows], [{"id", "passage"}] * 2)
            self.assertEqual(self.paths.call_count, 2)
            return dict(mode="support", ids=[rows[0]["id"]], prompt_tokens=91,
                        completion_tokens=28, cached_tokens=0, error=None)

        self.select.side_effect = proposal
        results = self.trial()
        self.retrieve.assert_called_once()
        self.assertIs(self.decide.call_args.args[1], self.pool)
        self.select.assert_called_once()
        self.assertGreaterEqual(self.paths.call_count, 4)
        self.assertGreaterEqual(self.snapshot.call_count, 2)
        self.assertEqual(set(results), {"deterministic", "model", "hybrid"})
        self.assertTrue(all(p.parts == PARTS for p in results.values()))
        for text in ("synthetic", "sail", "Z21", "handbook"):
            self.assertNotIn(text, json.dumps(self.stats))

    def test_failure_before_or_after_send_never_exposes_a_pick(self):
        self.setup_trial()
        self.current.return_value = {}
        with self.assertRaises(ValueError):
            self.trial()
        self.retrieve.assert_not_called()
        self.select.assert_not_called()
        self.current.return_value = self.pin
        with patch.object(compare.query, "authorized_path", side_effect=ValueError):
            with self.assertRaises(ValueError):
                self.trial()
        self.select.assert_not_called()

        def revoke(*args):
            self.current.return_value = {}
            return dict(mode="abstain", ids=[], prompt_tokens=10, completion_tokens=8,
                        cached_tokens=0, error=None)

        self.select.side_effect = revoke
        with self.assertRaises(ValueError):
            self.trial()
        self.select.assert_called_once()

    def test_empty_pool_is_a_local_abstention(self):
        self.setup_trial()
        self.pool.choices = ()
        self.decide.return_value = ("abstained", [])
        self.assertTrue(all(p.mode == "abstain" for p in self.trial().values()))
        self.select.assert_not_called()
        self.assertEqual(self.stats["no_call"], 1)
