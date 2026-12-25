"""R03/R17/R42/R70. Public synthetic inputs for the qualified bundle boundary."""
from hashlib import sha256
import unittest

from neat import core
from . import bridge


def fixture():
    def document(name, pages, assets):
        ref = dict(key=f"sources/rig/r1/{name}.pdf", version="v1", sha256=core.identify("pdf", name))
        return dict(source=ref, pages=pages, assets=assets)

    def part(line, quote, role="passage", occurrence=None, page=1, region=None):
        return dict(page=page, label=str(16 + page), line=line, method="native", quote=quote,
                    occurrence=occurrence, role=role, region=region)

    first, second, other = ("1"*64, "2"*64, "3"*64)
    table = dict(key="T8", kind="table", parts=[
        part(1, "Table T8: Drum parts.", "caption", first, region=[0, 0.1, 1, 0.6]),
        part(2, "Caps 3", "row", first),
        part(3, "Bolts 8", "row", first),
        part(1, "Table T8 (continued): Drum parts.", "continuation", second, 3),
        part(2, "Stops 9", "row", second, 3)])
    figure = dict(key="F4", kind="figure", parts=[part(5, "Figure F4: Drum.", "caption", other)])
    guide = [dict(key="parts", kind="definition", parts=[part(1, "parts: See T8.")]),
             dict(key="drum", kind="text", parts=[part(2, "drum: See Also F4 and T8.")])]
    links = [dict(source="parts", target="T8", relation="redirect", part=0, start=11),
             dict(source="drum", target="F4", relation="see_also", part=0, start=15),
             dict(source="drum", target="T8", relation="see_also", part=0, start=22)]
    return dict(schema="qualified/v2", scope="rig", edition="r1", links=links,
                documents=dict(guide=document("guide", 1, guide), atlas=document("atlas", 3, [table, figure])))


def project(doc, verify=lambda m: True):
    raw = core.canonical(doc)
    return bridge.project(raw, sha256(raw).hexdigest(), verify)


class Bundle(unittest.TestCase):
    def test_parts_and_routes(self):
        index, occurrences, edges = project(fixture(), lambda m: m == fixture())
        self.assertEqual(index["sources"], {k: d["source"] for k, d in fixture()["documents"].items()})
        by_key = {a["key"]: a for a in index["assets"]}
        table = by_key["T8"]["parts"]
        self.assertEqual([(p["role"], p["page"], occurrences[p["id"]]) for p in table],
                         [("caption", 1, "1"*64), ("row", 1, "1"*64), ("row", 1, "1"*64),
                          ("continuation", 3, "2"*64), ("row", 3, "2"*64)])
        self.assertEqual(table[0]["region"], [0, 0.1, 1, 0.6])
        self.assertEqual([p["quote"] for p in table if p["role"] == "row"], ["Caps 3", "Bolts 8", "Stops 9"])
        self.assertEqual(occurrences[by_key["F4"]["parts"][0]["id"]], "3"*64)
        self.assertEqual(len(occurrences), 8)
        self.assertEqual(bridge.route(index, edges, "parts"), ("redirect", ["parts", "T8"]))
        self.assertEqual(bridge.route(index, edges, "drum"), ("ambiguous", ["F4", "T8"]))

    def test_occurrence_and_role_boundaries(self):
        for i, edit in [(0, dict(role="continuation")), (1, dict(occurrence=None)),
                        (1, dict(occurrence="3"*64)), (2, dict(line=4)), (2, dict(page=2, label="18")),
                        (2, dict(region=[0, 0, 1, 1])), (3, dict(occurrence="1"*64)),
                        (3, dict(role="caption")), (4, dict(occurrence="1"*64))]:
            doc = fixture()
            doc["documents"]["atlas"]["assets"][0]["parts"][i].update(edit)
            with self.subTest(i=i, edit=edit), self.assertRaises(ValueError):
                project(doc)
        for box in ([0, 0, 1], [False, 0, 1, 1], [0, 1, 1, 1], [0, 0, 1.1, 1], [0.9, 0, 0.1, 1]):
            doc = fixture()
            doc["documents"]["atlas"]["assets"][0]["parts"][0]["region"] = box
            with self.subTest(box=box), self.assertRaises(ValueError):
                project(doc)

    def test_bundle_limits_and_verification(self):
        for case in ("pages", "key", "source", "occurrence", "anchor"):
            doc = fixture()
            guide = doc["documents"]["guide"]
            if case == "pages":
                guide["pages"] = 190
            elif case == "key":
                guide["assets"].append(dict(key="t8", kind="text", parts=[
                    dict(guide["assets"][1]["parts"][0], line=3, quote="t8")]))
            elif case == "source":
                guide["source"]["key"] = "sources/rig/r2/guide.pdf"
            elif case == "occurrence":
                guide["assets"].append(dict(key="G7", kind="figure", parts=[
                    dict(guide["assets"][1]["parts"][0], role="caption", occurrence="3"*64,
                         line=3, quote="Figure G7: Gear.")]))
            else:
                doc["links"][1]["start"] = 1
            with self.subTest(case=case), self.assertRaises(ValueError):
                project(doc)
        with self.assertRaises(ValueError):
            project(fixture(), lambda m: False)
