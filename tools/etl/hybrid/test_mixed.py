"""R70. Require independent evidence in both raw lanes across the edition switch."""
import unittest

from . import mixed


class MixedEditions(unittest.TestCase):
    def setUp(self):
        self.old = {f"r1-{i}": .1 for i in range(1, 37)}
        self.neighbors = {k: .96 for k in list(self.old)[:32]}
        self.current = ({"r2-1": 2.0}, {"r2-1": .94})

    def test_fulltext_scores_are_index_local(self):
        receipt = mixed._measure((self.old, self.neighbors), self.current)
        self.assertEqual(receipt, dict(old_matches=36, stronger_vectors=32,
                                       current_fulltext=True, current_vector=True))

    def test_require_more_old_matches_than_ann_limit_and_stronger_neighbors(self):
        for previous in ((self.neighbors, self.neighbors),
                         (self.old, {**self.neighbors, "r1-1": .94})):
            with self.assertRaises(ValueError):
                mixed._measure(previous, self.current)

    def test_one_lane_cannot_rescue_another(self):
        lexical, vector = self.current
        for results in (({}, vector), (lexical, {}), (lexical, {"r2-2": .95, **vector}),
                        (lexical, {**vector, "r1-1": .91}), ({**lexical, "r1-1": .1}, vector)):
            with self.assertRaises(ValueError):
                mixed._measure((self.old, self.neighbors), results)
