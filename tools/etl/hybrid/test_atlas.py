"""R01–R04/R11. Independent synthetic atlas downstream expectations."""
from tempfile import TemporaryDirectory
import unittest

from tools.etl import capacity as cap
from tools.etl.pipeline import Objects
from . import atlas


# Exact synthetic keys, original physical pages, printed labels and kinds.
ATLAS = {
    "SAMPLE ATLAS": ("text", [(1, None)]),
    "Lumet 0001": ("definition", [(2, None)]),
    "F5": ("figure", [(16, "G-13"), (17, "G-14")]),
    "T1": ("table", [(80, "G-77"), (81, "G-78")]),
    "T11": ("table", [(190, "G-187")]),
    "Lumet 1588": ("definition", [(190, "G-187")]),
}


class Atlas(unittest.TestCase):
    def test_no_seal_or_ticket(self):
        with TemporaryDirectory() as folder:
            store = Objects(folder)
            with self.assertRaises(ValueError):
                atlas.current(store, "reader")
            with self.assertRaises(ValueError):
                atlas.stage(store, None, {})
            self.assertIsNone(store.read("HEAD#" + cap.SCOPE))

    def test_occurrence_belongs_only_to_the_caption(self):
        pages = [
            dict(method="ocr", lines=["SAMPLE ATLAS"]),
            dict(method="native", lines=["Lumet 0001: One.", "Figure F5: Exposure."]),
            dict(method="native", lines=["Page G-1", "Figure F5 (continued): Second exposure."]),
        ]
        assets, occurrences = atlas._assets("a" * 64, pages, [None, None, "G-1"], {2: "first", 3: "next"})
        self.assertEqual([a["key"] for a in assets], ["SAMPLE ATLAS", "Lumet 0001", "F5"])
        self.assertEqual([a["kind"] for a in assets], ["text", "definition", "figure"])
        self.assertEqual([occurrences[p["id"]] for a in assets for p in a["parts"]],
                         [None, None, "first", "next"])
        self.assertEqual([p["line"] for p in assets[-1]["parts"]], [2, 2])
        with self.assertRaises(ValueError):
            atlas._assets("a" * 64, pages, [None, None, "G-1"], {2: "first"})

    def test_capacity_checkpoint_alone_never_authorizes_a_read(self):
        with TemporaryDirectory() as folder:
            store = Objects(folder)
            seal = cap._save(store, "seal", {})
            store.checkpoint(cap.SEAL, seal)
            with self.assertRaises(ValueError):
                atlas.cite(store, None, {}, {}, "reader", "T11")
            with self.assertRaises(ValueError):
                atlas.stage(store, None, seal)
            self.assertIsNone(store.read("HYBRID#atlas"))


# These two retrieval probes contain neither exact key. No answer is claimed.
TILES = (("Light sample from tile 0001", "Lumet 0001"),
         ("Light sample from tile 1588", "Lumet 1588"))
