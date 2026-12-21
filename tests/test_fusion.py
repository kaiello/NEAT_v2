"""R37. First-stage ranks are secondary to authorization and evidence."""
import unittest


class Fusion(unittest.TestCase):
    def test_two_second_places_beat_single_channel_leaders(self):
        from neat.intent import fuse
        docs = {"lex": "ink ink ink", "both": "ink film paper", "dense": "dye film paper"}
        self.assertEqual(fuse("ink", docs, None)[0][0], "lex")
        scores = {"lex": .6, "both": .88, "dense": .9}
        self.assertEqual(fuse("ink", docs, scores)[0][0], "both")
        self.assertEqual(fuse("ink", docs, scores), fuse("ink", dict(reversed(docs.items())), scores))

    def test_invalid_never_enters_fusion(self):
        from neat.intent import fuse
        for bad in (True, float("nan"), .0 - 1.4, float("inf"), "0.9"):
            with self.assertRaises(ValueError):
                fuse("ink", {"a": "film"}, {"a": bad})
        with self.assertRaises(ValueError):
            fuse("ink", {"a": "film"}, {"b": .92})
        self.assertEqual(fuse("ink", {"a": "film"}, {"a": .55}), [])

    def test_unresolved_tie_remains_a_tie(self):
        from neat.intent import fuse
        hits = fuse("cotton roll", {"a": "cotton roll", "b": "cotton roll"}, {"a": .89, "b": .89})
        self.assertEqual(hits[0][1], hits[1][1])

    def test_tie_spanning_cutoff_does_not_prefer_early_keys(self):
        from neat.intent import fuse
        docs = {f"k{i}": "same words" for i in range(9)}
        scores = dict.fromkeys(docs, .5)
        scores.update(k0=.80, k8=.97)
        self.assertEqual(fuse("same", docs, scores)[0][0], "k8")

    def test_fusion_reorders_supported_passages_without_overriding_ambiguity(self):
        from neat.nlp import select
        from tests.test_context import record
        docs = [record("P1", "Figure P1: Oak shelf.", kind="figure"),
                record("P2", "Figure P2: Oak shelf beside the door.", kind="figure")]
        query = "Show a caption for the oak shelf"
        self.assertEqual(select(query, docs, None)[1], [("P1", "lexical")])
        self.assertEqual(select(query, docs, lambda *_: [.71, .9])[1], [("P2", "hybrid")])
        self.assertEqual(select("Show a caption for the oak shelf beside a lift", docs,
                                lambda *_: [1., 1.]), ("abstained", []))
