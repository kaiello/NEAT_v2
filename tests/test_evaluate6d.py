"""R54. Independent controls for the public measurement script."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from neat import handlers
from tests.card6d_cases import Case

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools"), *sys.path]):
    import evaluate6d as evaluate


class OrderedSupport(unittest.TestCase):
    def setUp(self) -> None:
        self.case = Case(question="Show P4 and T9", mode="support", expected=["P4", "T9"])
        self.truth = [("P4", 0), ("T9", 0), ("T9", 1)]
        self.got = dict(status="sources", candidates=["P4", "T9"])

    def test_seed_and_evidence_order_both_matter(self) -> None:
        ok = evaluate.grade(self.case, self.truth, self.got, self.truth)
        self.assertTrue(ok.matched and ok.exact_evidence)
        reversed_seeds = dict(self.got, candidates=["T9", "P4"])
        self.assertFalse(evaluate.grade(self.case, self.truth, reversed_seeds, self.truth).matched)
        bad = evaluate.grade(self.case, self.truth, self.got, self.truth[::-1])
        self.assertFalse(bad.matched or bad.exact_evidence)
        self.assertTrue(bad.wrong_evidence)
        self.assertEqual((bad.wrong_parts, bad.missing_parts), (0, 0))

    def test_partial_duplicate_and_absent(self) -> None:
        for actual, extra, missing in ((self.truth[:2], 0, 1),
                                       (self.truth + [("T9", 1)], 1, 0),
                                       (self.truth[:2] + [("Q7", 0)], 1, 1),
                                       ([], 0, 3)):
            result = evaluate.grade(self.case, self.truth, self.got, actual)
            self.assertFalse(result.matched)
            self.assertEqual(result.wrong_evidence, bool(actual))
            self.assertEqual((result.wrong_parts, result.missing_parts), (extra, missing))

    def test_no_evidence_on_ties_or_negatives(self) -> None:
        tie = Case(question="Open the latch", mode="ambiguous", expected=["M3", "M4"])
        denied = Case(question="Open M5", mode="abstain", expected=[])
        choices = dict(status="ambiguous", candidates=["M4", "M3"])
        self.assertTrue(evaluate.grade(tie, [], choices, []).matched)
        self.assertFalse(evaluate.grade(tie, [], choices, self.truth).matched)
        self.assertFalse(evaluate.grade(tie, [], self.got, []).matched)
        self.assertTrue(evaluate.grade(denied, [], dict(status="abstained"), []).matched)
        wrong = evaluate.grade(denied, [], self.got, self.truth)
        self.assertFalse(wrong.matched)
        self.assertTrue(wrong.unsupported_answers and wrong.wrong_evidence)
        self.assertEqual(wrong.wrong_parts, 3)


class RecallBoundary(unittest.TestCase):
    def setUp(self) -> None:
        self.head = {"build": "a" * 64, "generation": 1, "ticket": "b" * 64}
        self.rt = handlers.Runtime(Mock(), "book", ranker=Mock(return_value=[0.8]))
        self.current = self.enterContext(patch.object(evaluate.query, "current", return_value=self.head))
        self.nodes = [
            dict(id="a", key="ring", kind="definition", see="F7", parts=[dict(id="r")]),
            dict(id="b", key="F7", kind="figure", parts=[dict(id="p"), dict(id="q")]),
        ]
        self.enterContext(patch.object(evaluate.query, "snapshot",
                                       return_value=({"assets": self.nodes}, {})))
        self.path = self.enterContext(patch.object(evaluate.query, "authorized_path",
                                                   return_value=([], self.nodes)))
        self.pool = SimpleNamespace(choices=(SimpleNamespace(key="ring", part=0),))

    def test_candidate_covers_all_reachable_parts(self) -> None:
        retrieve = Mock(return_value=self.pool)
        keys, parts = evaluate.candidates(self.rt, self.head, "ring", retrieve)
        self.assertEqual(keys, {"ring"})
        self.assertEqual(parts, {("ring", 0), ("F7", 0), ("F7", 1)})
        self.path.assert_called_once()

    def test_stale_ticket_before_or_during_ranking(self) -> None:
        self.current.return_value = dict(self.head, ticket="c" * 64)
        retrieve = Mock(return_value=self.pool)
        with self.assertRaises(ValueError):
            evaluate.candidates(self.rt, self.head, "ring", retrieve)
        retrieve.assert_not_called()
        self.current.return_value = self.head

        def revoke(*_):
            self.current.return_value = dict(self.head, generation=2)
            return [0.8]

        def score(question, nodes, ranker):
            ranker(question, ["r"])
            return self.pool

        self.rt.ranker.side_effect = revoke
        with self.assertRaises(ValueError):
            evaluate.candidates(self.rt, self.head, "ring", score)
        self.path.assert_not_called()


class Publication(unittest.TestCase):
    def test_grants_survive_normalization_and_revoke(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory()))
        evaluate.pack(root / "public")
        doc, originals, _ = evaluate.verify.read_pack(root / "public")
        rt = handlers.Runtime(evaluate.LocalStore(root / "objects"), "loom", Mock(),
                              issuer="local", audience="local")
        trial = evaluate.publish(rt, doc, originals)
        self.assertEqual(trial.head["access"], dict(read=["limited", "reader"], source=["reader"]))
        evaluate.revoke(trial, set())
        self.assertEqual(rt.store.read("HEAD#loom")["access"], dict(read=[], source=[]))
