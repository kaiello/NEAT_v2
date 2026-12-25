"""R70/R71. An opt-in staging profile must leave older imports unchanged."""
from hashlib import sha256
import unittest

from neat import core
from . import bridge
from .test_bundle import fixture


def approved(counts):
    docs = {}
    for n, pages in enumerate(counts):
        name = f"sheet{n}"
        ref = dict(key=f"sources/rig/r1/{name}.pdf", version="r7", sha256=core.identify("original", n))
        part = dict(page=pages, label=None, line=1, method="native", quote="Test note.",
                    occurrence=None, region=None, role="passage")
        docs[name] = dict(source=ref, pages=pages, assets=[dict(key=f"N{n}", kind="text", parts=[part])],
                          size=100, transcript=core.identify("transcript", n))
    return dict(schema="qualified/v3", scope="rig", edition="r1", documents=docs, links=[])


def project(doc, *, volume=True):
    raw = core.canonical(doc)
    return bridge.project(raw, sha256(raw).hexdigest(), lambda m: m == doc, volume=volume)


class Limits(unittest.TestCase):
    def test_original_coordinates_and_bounds(self):
        for counts in ([193], [1024, 1024], [128]*16):
            index, parts, edges = project(approved(counts))
            self.assertEqual(len(parts), len(counts))
            self.assertEqual(sorted(p["parts"][0]["page"] for p in index["assets"]), sorted(counts))
            self.assertEqual(edges, [])
        for counts in ([0], [True], [1025], [1024, 1024, 1], [1]*17):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                project(approved(counts))

    def test_explicit_profile_only(self):
        old = fixture()
        project(old, volume=False)
        with self.assertRaises(ValueError):
            project(old)
        old["documents"]["atlas"]["pages"] = 192
        with self.assertRaises(ValueError):
            project(old, volume=False)
        with self.assertRaises(ValueError):
            project(approved([193]), volume=False)
        for field, value in (("transcript", ""), ("size", True), ("size", 64*1024**2+1)):
            doc = approved([193])
            doc["documents"]["sheet0"][field] = value
            with self.assertRaises(ValueError):
                project(doc)

    def test_no_alias_or_part_relaxation(self):
        for fault in ("source", "key", "role", "asset_count"):
            doc = approved([128, 128])
            first, second = doc["documents"].values()
            if fault == "source":
                second["source"]["sha256"] = first["source"]["sha256"]
            elif fault == "key":
                second["assets"][0]["key"] = first["assets"][0]["key"].lower()
            elif fault == "role":
                first["assets"][0]["parts"][0]["role"] = "row"
            else:
                first["assets"] *= 2049
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                project(doc)
