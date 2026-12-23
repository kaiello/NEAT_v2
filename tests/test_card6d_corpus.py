"""R50–R54. Validate the public loom pack without invoking any selector."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from neat import core
from neat.extract import extract
from neat.store import LocalStore
from tests.card6d_cases import CASES, TRUTH, Evidence, pack
from tests.test_handoff import verify


class LoomCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        work = Path(cls.enterClassContext(TemporaryDirectory()))
        root = work / "pack"
        pack(root)
        doc, originals, cls.cases = verify.read_pack(root)
        store = LocalStore(work / "local")
        ref = verify.staged(store, doc, originals)
        pages = {name: extract(raw) for name, raw in originals.items()}
        cls.projected = core.project(doc, pages, ref, "loom")
        build = core.ingest(store, "loom", {"manifest": ref})["build"]
        cls.ingested, cls.reopened = core.load(store, "loom", build)
        cls.originals = originals
        cls.assets = {a["key"]: a for a in cls.projected["assets"]}

    def test_round_trip(self) -> None:
        self.assertEqual(set(self.originals), {"primer", "ledger", "atlas"})
        self.assertTrue(self.originals == self.reopened)
        self.assertTrue(self.projected == self.ingested)
        self.assertEqual(self.cases, CASES)
        self.assertEqual(len(self.assets), 16)
        self.assertEqual({name: len(pages) for name, pages in self.projected["pages"].items()},
                         {"primer": 2, "ledger": 3, "atlas": 4})
        self.assertEqual({a["kind"] for a in self.assets.values()},
                         {"text", "image", "definition", "figure", "table"})

    def test_complete_ordered_truth(self) -> None:
        self.assertEqual(len({c["question"] for c in self.cases}), 36)
        self.assertEqual(Counter(c["mode"] for c in self.cases),
                         {"support": 18, "ambiguous": 5, "abstain": 13})
        self.assertEqual(sum(map(len, TRUTH)), 57)
        for n, (case, parts) in enumerate(zip(self.cases, TRUTH, strict=True), 1):
            with self.subTest(n=n):
                complete: list[Evidence] = []
                if case["mode"] == "support":
                    for seed in case["expected"]:
                        node = self.assets[seed]
                        while True:
                            for offset in range(len(node["parts"])):
                                part = node["key"], offset
                                if part not in complete:
                                    complete.append(part)
                            if "see" not in node:
                                break
                            node = self.assets[node["see"]]
                self.assertEqual(parts, complete)

    def test_printed_locations_and_late_qualifiers(self) -> None:
        route = ["cloth index", "pick register", "F27"]
        self.assertEqual([(p["document"], p["page"], p["label"]) for key in route
                          for p in self.assets[key]["parts"]],
                         [("primer", 1, "P-7"), ("ledger", 1, "L-11"),
                          ("atlas", 1, "A-21"), ("atlas", 2, "A-22")])
        self.assertEqual([p["page"] for p in self.assets["T88"]["parts"]], [2] * 5 + [3] * 5)
        for key, late in (("morning run", "violet chalk stripe"), ("evening run", "copper tally")):
            line = self.assets[key]["parts"][0]["quote"]
            self.assertIn(late, line[256:])
            self.assertNotIn(late, line[:256])
