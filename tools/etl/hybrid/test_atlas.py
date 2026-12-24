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
