"""R07/R37/R51. Public synthetic comparisons and independent support truth."""
from math import isclose
import os
import unittest

from neat import rank
from tests.bench_cases import TRUTH
from tools.etl import embeddings
from . import native

# Ranking probes, not expected answers. Include literals and wording with no
# verbatim overlap. Page probes name only the printed anchors on that page.
PROBES = (
    ("mesh screen before fan", "inlet filter"),
    ("felt after the fan", "outlet filter"),
    ("carriage track", "focus rail"),
    ("cloth for cleaning a mirror", "lens cloth"),
    ("penalty for late library books", None),
    ("warning for overdue maintenance", "status flag"),
    ("red status flag", "status flag"),
    ("light after air cycle", "ready light"),
    ("locking pin", "F21A"),
    ("closed latch", "F21A"),
    ("alignment target", "I8"),
    ("open latch", "F21B"),
    ("service kit", "T7"),
    ("foam pads", "T7"),
    ("lens caps", "T7"),
    ("square tile reverse", "Q4"),
    ("spare protective covers for optics", "T7"),
)

# Exact support, with a separate named redirect edge before the destination.
SUPPORT = (
    ("purge lamp", ("purge lamp", "ready light")),
    ("latch service", ("latch service", "F21A")),
    ("Show figure F21B", ("F21B",)),
    ("I8", ("I8",)),
    ("Q4", ("Q4",)),
    ("focus rail", ("focus rail",)),
    ("status flag", ("status flag",)),
    ("lens cloth", ("lens cloth",)),
    ("How many lens caps in T7?", ("T7",)),
    ("Show the closed latch figure", ("F21A",)),
    ("Show the alignment target image", ("I8",)),
)
REFUSE = ("Show F21C", "What does F21A mean?", "Show the broken latch figure",
          "How many copper screws in T7?", "Show T7 lens caps 3", "Show F21A and X99",
          "penalty for late library books", "What is the voltage of the ready light?")
AMBIGUOUS = ("Show F21", "Show the latch figure")


def truth(key, edition):
    if key == "Q4":
        return [("plates", 1, None, 1, "Figure Q4: Square tile."),
                ("plates", 2, None, 1, "Figure Q4 (continued): Square tile reverse.")]
    if edition == "r1":
        return TRUTH[key]
    return [(doc, page + (doc == "atlas"), label, line,
             quote.replace("green beacon", "blue beacon").replace("Lens caps 2", "Lens caps 4"))
            for doc, page, label, line, quote in TRUTH[key]]


class Search(unittest.TestCase):
    def test_fusion_overfetch_and_exact_priority(self):
        scores = {str(i): 1.0 / (i + 1) for i in range(12)}
        self.assertEqual(native.fuse([scores], ["10"])[:3], ["10", "0", "1"])
        self.assertEqual(native.fuse([scores, {"6": 0.8}])[0], "6")
        self.assertEqual(native.fuse([{"B": 0.8, "A": 0.8}]), ["A", "B"])
        self.assertEqual(native.fuse([dict(reversed(scores.items()))]), list("01234567"))

    def test_literal_lucene_terms(self):
        self.assertEqual(native.literal('A+B:"test" OR *'), '"a" "b" "test" "or"')
        self.assertEqual(native.literal("!?*"), "")

    def test_ticket_and_revision(self):
        head = dict(scope="bench", edition="r1", build="b"*64, generation=1,
                    access=dict(read=["reader", "limited"], source=["reader"]))
        from neat.core import identify
        head["ticket"] = identify("ticket", head)
        native.check(head, head, "reader")
        for bad in (dict(build="0"*64), dict(scope="atlas"), dict(edition="r2"),
                    dict(ticket="x"), dict(generation=2), dict(access=dict(read=[], source=[]))):
            with self.assertRaises(ValueError):
                native.check(head, dict(head, **bad), "reader")
        for who in ("limited", "missing"):
            with self.assertRaises(ValueError):
                native.check(head, head, who)

    def test_table_cells_are_reviewed_exact_spans(self):
        self.assertEqual(native.cells("r1", "T7", "Lens caps 2"), ["Lens caps", "2"])
        self.assertEqual(native.cells("r2", "T7", "Lens caps 4"), ["Lens caps", "4"])
        for row in ("Lens caps 4", "Lens caps 2 kg", "Copper screws 1"):
            with self.assertRaises(ValueError):
                native.cells("r1", "T7", row)
        with self.assertRaises(ValueError):
            native.cells("r1", "T8", "Lens caps 2")

    @unittest.skipUnless(os.environ.get("NEAT_RANK_TEST") == "1", "local E5 required")
    def test_query_matches_frozen_encoder(self):
        question = "Where is the lock?"
        lines = ["Closed latch.", "Lens caps 2"]
        expected = rank.scorer()(question, lines)
        q = embeddings.query_vector(question)
        self.assertEqual(len(q), 384)
        for row, score in zip(embeddings.encode(lines)["rows"], expected, strict=True):
            actual = sum(x*y for x, y in zip(q, row["vector"], strict=True))
            self.assertTrue(isclose(actual, score, abs_tol=1e-6))
        for invalid in ("", " ", "word " * 515):
            with self.assertRaises(ValueError):
                embeddings.query_vector(invalid)
