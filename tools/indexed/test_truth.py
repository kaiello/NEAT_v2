"""R71. Change one field at a time, including internally consistent wrong identities."""
from copy import deepcopy
import unittest

from neat import core
from .grading import Case, Line, grade


class Audit(unittest.TestCase):
    def setUp(self):
        from .grading import Release

        self.lines = (Line("lever", "definition", "folio", 1, "i", 2, "lever: See Z9."),
                      Line("Z9", "figure", "folio", 1, "i", 3, "Figure Z9: Base."),
                      Line("Z9", "figure", "folio", 2, "ii", 2, "Figure Z9 (continued): Rim."))
        start, first, last = self.lines
        rev = Release("shop", "r4", 8, "c"*64, {"folio": ("v9", "b"*64)},
                      {first: "1"*64, last: "2"*64}, {}, True)
        self.case = Case("Which figure does lever point to?", "support", ("lever",),
                         (("lever", "Z9"),), (start, last), (first,), status="sources",
                         via=(("DIRECT", "REDIRECT"),), release=rev)
        self.rows = [dict(line._asdict(), occurrence=rev.occurrences.get(line),
                          role="context" if line == first else "support", index=line.page-1)
                     for line in self.lines]

    def result(self):
        path = []
        for row in self.rows:
            aid = row["asset_id"] = core.identify("asset", "c"*64, "folio", row["asset"], row["kind"])
            anchor = {k: row[k] for k in ("page", "label", "line", "method", "quote", "occurrence")}
            eid = row["id"] = core.identify("qualified-segment", aid, anchor)
            n = row["page"]
            row["link"] = (f"/pilot/v1/source/{eid}?edition=r4&generation=8&build={'c'*64}"
                           f"&document=folio&page={n}#page={n}")
            if not path or path[-1]["id"] != aid:
                path.append(dict(id=aid, via="REDIRECT" if path else "DIRECT", evidence=[]))
            path[-1]["evidence"].append(eid)
        return dict(status="sources", candidates=["lever"], evidence=self.rows, scope="shop",
                    edition="r4", generation=8, build="c"*64,
                    sources=dict(folio=dict(version="v9", sha256="b"*64)),
                    hits=[dict(seed="lever", basis="hybrid", relevance="lookup", path=path)])

    def test_binding_and_disposition(self):
        result = self.result()
        self.assertTrue(grade(self.case, result, indexed=True)["matched"])
        for field, bad in (("generation", 7), ("edition", "r3"), ("scope", "other"),
                           ("build", "f"*64), ("sources", dict(folio=dict(version="v8", sha256="b"*64)))):
            self.assertFalse(grade(self.case, dict(result, **{field: bad}), indexed=True)["matched"])
        wrong = deepcopy(result)
        wrong.update(status="verified", path=wrong.pop("hits")[0]["path"])
        self.assertFalse(grade(self.case, wrong, indexed=True)["matched"])
        result["hits"][0]["path"][1]["via"] = "SEE_ALSO"
        self.assertFalse(grade(self.case, result, indexed=True)["matched"])

    def test_missing_links_and_rows_are_separate(self):
        result = self.result()
        del self.rows[-1]["link"]
        score = grade(self.case, result, indexed=True)
        self.assertEqual((score["missing"], score["missing_links"], score["matched"]), (0, 1, False))
        self.rows.pop()
        score = grade(self.case, self.result(), indexed=True)
        self.assertEqual((score["missing"], score["missing_links"], score["matched"]), (1, 0, False))

    def test_context_position_even_if_graph_matches(self):
        self.rows[1:] = self.rows[:0:-1]
        result = grade(self.case, self.result(), indexed=True)
        self.assertFalse(result["ordered"])
        self.assertFalse(result["matched"])

    def test_wrong_same_page_occurrence_with_consistently_rekeyed_segment(self):
        from .cases import BLUE, RED, BOOK_REVIEW
        case = next(c for c in BOOK_REVIEW if c.expected == ("A2", "A1"))
        rev = case.release
        self.assertEqual(RED.page, BLUE.page)
        self.assertNotEqual(rev.occurrences[RED], rev.occurrences[BLUE])
        self.rows[1]["occurrence"] = rev.occurrences[BLUE]
        self.assertFalse(grade(self.case, self.result(), indexed=True)["matched"])
        result = self.result()
        result["evidence"][2]["link"] = result["evidence"][2]["link"].replace("#page=2", "#page=1")
        self.assertFalse(grade(self.case, result, indexed=True)["matched"])
