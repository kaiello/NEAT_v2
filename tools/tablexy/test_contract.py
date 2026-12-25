"""Structural controls without any graph writes, external models or original authority."""
from hashlib import sha256
from unittest import TestCase

from neat import core
from tools.etl.hybrid import bridge
from . import fixture, question, reader, sample
from .contract import SCHEMA, Review, compile_review


class Structure(TestCase):
    def setUp(self):
        ref = dict(key="sources/test/r1/ledger.pdf", version="v1", sha256="9"*64)
        parts = [dict(page=n, label=f"S-{n}", quote=fixture.CAP[n], line=1, method="native",
                      region=None, occurrence=str(n)*64, role="caption" if n == 4 else "continuation")
                 for n in (4, 5)]
        doc = dict(schema="qualified/v2", scope="test", edition="r1", links=[],
                   documents=dict(ledger=dict(pages=5, source=ref, assets=[dict(
                       key="T8", kind="table", parts=parts)])))
        raw = core.canonical(doc)
        self.index, _, _ = bridge.project(raw, sha256(raw).hexdigest(), lambda m: m == doc)
        self.head = dict(scope="test", edition="r1", build=self.index["build"], ticket="a"*64)
        a, b = self.index["assets"][0]["parts"]
        self.doc = dict(schema=SCHEMA, scope="test", edition="r1", build=self.head["build"],
                        fragments=[sample._fragment(4, dict(a, occurrence="4"*64), "T8", ref, None),
                                   sample._fragment(5, dict(b, occurrence="5"*64), "T8", ref, a["id"])])
        self.doc = core.decode(core.canonical(self.doc))

    def compile(self, doc, allowed=True, *, axes=None):
        raw = core.canonical(doc)
        # Simulate an independently pinned input to isolate structural rejection.
        review = Review(sha256(raw).hexdigest(), lambda: raw, lambda *_: allowed)
        return compile_review(review, self.head, self.index, axes=axes)

    def test_independent_authority_and_sparse_slots(self):
        with self.assertRaises(ValueError):
            self.compile(self.doc, False)
        paths, edges = self.compile(self.doc)
        self.assertEqual((len(paths), len({v["cell"] for v in edges})), (31, 29))
        self.assertEqual(len({e["column"] for e in edges}), 8)
        self.assertEqual(len({e["row"] for e in edges}), 8)
        # One merged span still has its other printed slot. Never fill a missing edge.
        del self.doc["fragments"][0]["bindings"][9]
        self.assertEqual(len(self.compile(self.doc)[0]), 30)

    def test_correspondence(self):
        for change in (
            lambda a, b: a["columns"][0].update(headers=[]),
            lambda a, b: a["columns"][0].update(headers=["r0c4", "r1c2"]),
            lambda a, b: a["rows"][0].update(headers=["r2c0", "r3c1"]),
            lambda a, b: a["bindings"][2].update(note=None),
            lambda a, b: a["bindings"][2].update(condition=None),
            lambda a, b: a["bindings"][2].update(condition="red bins"),
            lambda a, b: a["bindings"][2].update(unit="g"),
            lambda a, b: a["bindings"][8].update(scope=None),
            lambda a, b: a["bindings"][0].update(cell="r2c3"),
            lambda a, b: a["bindings"].append(a["bindings"][0]),
            lambda a, b: a["cells"]["r2c2"].update(span=[2, 3, 2, 4]),
            lambda a, b: a["cells"]["r2c2"].update(box=[1, 2, 900, 910]),
            lambda a, b: a["cells"]["r2c2"].update(line=0),
            lambda a, b: a["anchor"]["source"].update(version="v2"),
            lambda a, b: a["anchor"].update(page=5),
            lambda a, b: b["anchor"].update(previous=None),
            lambda a, b: b["anchor"].update(occurrence="8"*64),
        ):
            doc = core.decode(core.canonical(self.doc))
            change(*doc["fragments"])
            with self.subTest(line=change.__code__.co_firstlineno), self.assertRaises(ValueError):
                self.compile(doc)

    def resolve(self, text):
        axes = []
        paths, _ = self.compile(self.doc, axes=axes)
        digest = sha256(core.canonical(self.doc)).hexdigest()
        state, slot = reader._choose(axes, paths, digest, text, question.parse(text))
        return paths[slot]["cell"]["text"] if slot else state

    def test_axes_without_any_slot_still_compete(self):
        page = self.doc["fragments"][1]
        # Empty one entire North/Oak row and one entire Dry/Low column.
        page["cells"]["r1c3"]["text"] = "Low"
        for item in page["bindings"].copy():
            if item["row"] == 3 or item["column"] == 3:
                del page["cells"][item["cell"]]
                page["bindings"].remove(item)
        q = "XY T8 | X Dry (kg)/Low | Y North/Oak"
        self.assertEqual(self.resolve(q + " | ordinal 3"), "ambiguous")
        self.assertEqual(self.resolve(q + " | column 3"), "ambiguous")
        self.assertEqual(self.resolve(q + " | ordinal 3 | column 3"), "11")
        self.assertEqual(self.resolve(q + " | ordinal 4 | column 3"), "absent")
        self.assertEqual(self.resolve(q + " | ordinal 3 | column 4"), "absent")
        self.assertEqual(self.resolve(q.replace("North/Oak", "West/Lime")), "12")

    def test_literal_prefixes_before_qualifiers(self):
        page = self.doc["fragments"][0]
        page["cells"]["r2c3"]["state"] = "blocked"
        stem = "Find the value in table T8 for row West/Lime and column Dry (kg)/Low"
        for suffix in (" on page 4", " at ordinal 3", " at column ordinal 3", " in kg", " for blue bins"):
            page["cells"]["r1c3"]["text"] = "Low" + suffix
            with self.subTest(suffix=suffix):
                self.assertEqual(self.resolve(stem + suffix + "?"), "ambiguous")
        page["cells"]["r1c3"]["text"] = "Low on page 4"
        self.assertEqual(self.resolve(stem + " on page 4 in kg?"), "ambiguous")
        self.assertEqual(self.resolve("XY T8 | X Dry (kg)/Low | Y West/Lime | page 4 | unit kg"), "12")

    def test_full_literal_paths_before_sentence_punctuation(self):
        cells = self.doc["fragments"][0]["cells"]
        cells["r1c2"]["text"], cells["r1c3"]["text"] = "Ready", "Ready?"
        for row, left, right in (("West/Lime", "12", "18"), ("West/Pine", "14", "20"),
                                 ("East/Lime", "30-35", "30-35")):
            stem = f"Show the entry in table T8 for row {row} and column Dry (kg)/Ready"
            with self.subTest(row=row):
                self.assertEqual(self.resolve(stem + "?"), "ambiguous")
                self.assertEqual(self.resolve(stem), left)
                self.assertEqual(self.resolve(stem + "? on page 4"), right)
                self.assertEqual(self.resolve(f"XY T8 | X Dry (kg)/Ready? | Y {row}"), right)

    def test_row_and_column_literals_survive_qualifier_parsing(self):
        cells = self.doc["fragments"][0]["cells"]
        cells["r2c1"]["text"] = "Lime in kg!"
        cells["r3c1"]["text"] = "Lime"
        stem = "Find the entry in table T8 for row West/Lime in kg! and column Dry (kg)/Low"
        for label, tail in (("Low in kg?", " in kg?"), ("Low on page 4?", " on page 4?"),
                            ("Low at column ordinal 3?", " at column ordinal 3?"),
                            ("Low?!?", "?!?")):
            cells["r1c2"]["text"] = "Low?!" if tail == "?!?" else "Low"
            cells["r1c3"]["text"] = label
            with self.subTest(label=label):
                self.assertEqual(self.resolve(stem + tail), "ambiguous")
                self.assertEqual(self.resolve(f"XY T8 | X Dry (kg)/{label} | Y West/Lime in kg!"), "18")
                self.assertEqual(self.resolve(f"XY T8 | X Dry (kg)/{label} | Y West/Lime"), "20")
        cells["r1c2"]["text"] = "Low."
        cells["r1c3"]["text"] = "Low!"
        self.assertEqual(self.resolve(stem + "."), "12")
        self.assertEqual(self.resolve(stem + "!"), "18")
        self.assertEqual(self.resolve(stem.replace("Lime in kg!", "Lime") + "!"), "20")
        self.assertEqual(self.resolve(stem.replace("Lime in kg!", "Lime in kg") + "!"), "absent")
