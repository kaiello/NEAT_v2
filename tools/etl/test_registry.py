"""R61–R67. Compare independent physical shards to a single inventory pass."""
from copy import deepcopy
import unittest

from .check import prepare_collection

prepare_collection()

from neat.core import canonical
from tests.card8a_occurrences import edges, observe, sheets
from tests.card8a_portable import BytesStore
from tools.assets8a import portable
from tools.etl.registry import join


def inventory(raw: bytes, pages: list[int] | None = None) -> dict:
    doc = observe(raw, pages)
    doc.pop("layout")
    return doc


class Registry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = sheets("Figure A1: Main.", "Figure A1 (continued): Detail.",
                         "Table T2: Main.", "Table T2 (continued): Detail.")
        cls.parts = [inventory(cls.raw, [i]) for i in range(1, 5)]

    def test_reconcile_and_round_trip(self):
        before = canonical(self.parts)
        doc = join(self.parts)
        self.assertEqual(canonical(self.parts), before)
        self.assertEqual(canonical(doc), canonical(inventory(self.raw)))
        a, b, c, d = doc["assets"]
        self.assertEqual(edges(doc), [(b["id"], a["id"]), (d["id"], c["id"])])
        store = BytesStore()
        ref = store.put("sources/studio/r1/book.pdf", self.raw)
        plan = dict(page_count=4, pages=[1, 2, 3, 4])
        pointer = portable.export(store, doc, ref, plan=plan)
        self.assertEqual(doc, portable.load(store, pointer, scope="studio", original=ref, plan=plan))

    def test_duplicate_name_and_orphan(self):
        line = "Figure A1: Main."
        raw = sheets((line, line), "Figure A1 (continued): Detail.")
        doc = join([inventory(raw, [1]), inventory(raw, [2])])
        self.assertEqual(canonical(doc), canonical(inventory(raw)))
        self.assertEqual(edges(doc), [])
        self.assertEqual(len({a["id"] for a in doc["assets"]}), 3)
        self.assertEqual([a["reason"] for a in doc["assets"]],
                         ["duplicate_caption", "duplicate_caption", "missing_predecessor"])

    def test_exact_plan(self):
        a, b, c, d = self.parts
        for parts in ([], [a, c, d], [a, b, b, d], [b, a, c, d], self.parts + [d]):
            with self.subTest(count=len(parts)), self.assertRaises(ValueError):
                join(parts)

    def test_reject_mixed_and_corrupt(self):
        for field in ("edition", "version", "document", "profile", "sha256", "scope"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                join([dict(self.parts[0], **{field: "other"}), *self.parts[1:]])
        for field in ("id", "ref", "relations", "extra", "plan", "all_profiles"):
            parts = deepcopy(self.parts)
            second = parts[1]
            if field == "id":
                second["assets"][0]["id"] = parts[0]["assets"][0]["id"]
            elif field == "ref":
                second["pages"][0]["lines"][0]["ref"] = "#/texts/4"
            elif field == "relations":
                second["relations"].clear()
            elif field == "extra":
                second["extra"] = True
            elif field == "plan":
                second["plan"]["pages"] = [1]
            else:
                for part in parts:
                    part["profile"] = "unknown"
            with self.subTest(field=field), self.assertRaises(ValueError):
                join(parts)
