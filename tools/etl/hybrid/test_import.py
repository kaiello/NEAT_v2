"""R03/R11/R51. Two distinct captions on one page and multiple printed targets."""
from copy import deepcopy
from hashlib import sha256
import unittest

from neat import core
from . import bridge


def fixture():
    lines = ["switch: See Also A1 and A2.", "detent: See A1.", "Figure A1: Red.", "Figure A2: Blue."]
    segments = [dict(page=1, label="P-1", line=i, method="native", quote=q,
                     occurrence=core.identify("synthetic", i) if i > 2 else None)
                for i, q in enumerate(lines, 1)]
    assets = [dict(key=k, kind="definition" if i < 2 else "figure", parts=[p])
              for i, (k, p) in enumerate(zip(("switch", "detent", "A1", "A2"), segments))]
    links = [dict(source=k, part=0, start=lines[i].index(t), target=t, relation=r)
             for k, i, t, r in (("switch", 0, "A1", "see_also"), ("switch", 0, "A2", "see_also"),
                               ("detent", 1, "A1", "redirect"))]
    return dict(schema="qualified/v1", scope="test", edition="r1", document="book",
                source=dict(key="sources/test/r1/book.pdf", version="v1", sha256="1"*64),
                pages=1, assets=assets, links=links)


def project(doc):
    raw = core.canonical(doc)
    return bridge.project(raw, sha256(raw).hexdigest(), lambda m: m == fixture())


class Import(unittest.TestCase):
    def test_multiple_anchors(self):
        index, occurrences, edges = project(fixture())
        self.assertEqual(len(index["assets"]), 4)
        self.assertEqual(len(set(occurrences.values()) - {None}), 2)
        self.assertEqual(len(edges), 3)
        self.assertEqual(bridge.route(index, edges, "switch"), ("ambiguous", ["A1", "A2"]))
        self.assertEqual(bridge.route(index, edges, "detent"), ("redirect", ["detent", "A1"]))
        self.assertEqual(bridge.route(index, edges, "A9"), ("abstained", []))

    def test_fail_closed_on_ambiguous_redirect_or_bad_witness(self):
        original = fixture()
        bad = []
        for edit in (dict(start=0), dict(target="A3"), dict(relation="redirect")):
            changed = deepcopy(original)
            changed["links"][0].update(edit)
            bad.append(changed)
        changed = deepcopy(original)
        changed["assets"][3]["parts"][0]["occurrence"] = changed["assets"][2]["parts"][0]["occurrence"]
        bad.append(changed)
        for doc in bad:
            raw = core.canonical(doc)
            with self.assertRaises(ValueError):
                bridge.project(raw, sha256(raw).hexdigest(), lambda m: True)
        raw = core.canonical(original)
        with self.assertRaises(ValueError):
            bridge.project(raw, sha256(raw).hexdigest(), lambda m: False)
        with self.assertRaises(ValueError):
            bridge.project(raw, "0"*64, lambda m: True)

    def test_single_suggestion_does_not_redirect(self):
        doc = fixture()
        doc["links"] = doc["links"][:1]
        doc["assets"][0]["parts"][0]["quote"] = "switch: See Also A1."
        raw = core.canonical(doc)
        index, _, edges = bridge.project(raw, sha256(raw).hexdigest(), lambda m: m == doc)
        self.assertEqual(bridge.route(index, edges, "switch"), ("direct", ["switch"]))
        edges[0]["target"] = "A2"
        with self.assertRaises(ValueError):
            bridge.route(index, edges, "switch")

    def test_denied_before_manifest_or_vector_work(self):
        from . import qualified

        def deny(who):
            raise ValueError("denied")

        with self.assertRaises(ValueError):
            qualified.load(None, deny, "reader", "0"*64, lambda: self.fail("manifest"), lambda m: False)

    def test_same_pair_has_two_distinct_anchors(self):
        doc = fixture()
        source = doc["assets"][0]["parts"][0]
        source["quote"] += " Refer to A1."
        doc["links"].append(dict(source="switch", part=0, relation="reference",
                                 start=source["quote"].rindex("A1"), target="A1"))
        raw = core.canonical(doc)
        index, _, edges = bridge.project(raw, sha256(raw).hexdigest(), lambda m: m == doc)
        self.assertEqual(len(edges), 4)
        self.assertEqual(bridge.route(index, edges, "switch"), ("ambiguous", ["A1", "A2"]))
        self.assertEqual([e["relation"] for e in edges if e["source"] == "switch"],
                         ["see_also", "see_also", "reference"])
