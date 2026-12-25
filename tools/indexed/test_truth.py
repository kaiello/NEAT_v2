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
        for field, bad in (("generation", 7), ("generation", 8.0), ("edition", "r3"), ("scope", "other"),
                           ("build", "f"*64), ("sources", dict(folio=dict(version="v8", sha256="b"*64)))):
            self.assertFalse(grade(self.case, dict(result, **{field: bad}), indexed=True)["matched"])
        self.assertFalse(grade(self.case, dict(result, status="verified"), indexed=True)["matched"])
        self.assertFalse(grade(self.case, dict(result, path=[]), indexed=True)["matched"])
        wrong = deepcopy(result)
        wrong["evidence"][0]["index"] = False
        self.assertFalse(grade(self.case, wrong, indexed=True)["matched"])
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

    def test_page_fragment_and_release_query_are_independent(self):
        result = self.result()
        link = self.rows[2]["link"]
        for before, after in (("#page=2", "#page=1"), ("generation=8", "generation=9"),
                              ("edition=r4", "edition=r3"), ("page=2#", "page=3#")):
            self.rows[2]["link"] = link.replace(before, after)
            self.assertFalse(grade(self.case, result, indexed=True)["matched"])

    def test_wrong_same_page_occurrence_with_consistently_rekeyed_segments(self):
        from .cases import BLUE, RED, BOOK_REVIEW
        from .grading import check_identity

        case = next(c for c in BOOK_REVIEW if c.expected == ("A2", "A1"))
        rev = case.release
        self.assertEqual(RED.page, BLUE.page)
        self.assertNotEqual(rev.occurrences[RED], rev.occurrences[BLUE])
        for swap in (False, True):
            rows, hits = [], []
            for line, other in ((BLUE, RED), (RED, BLUE)):
                aid = core.identify("asset", rev.build, line.document, line.asset, line.kind)
                occ = rev.occurrences[other if swap else line]
                anchor = dict(page=line.page, label=line.label, line=line.line, quote=line.quote,
                              method=line.method, occurrence=occ)
                eid = core.identify("qualified-segment", aid, anchor)
                link = (f"/pilot/v1/source/{eid}?edition={rev.edition}&generation={rev.generation}"
                        f"&build={rev.build}&document={line.document}&page=1#page=1")
                rows.append(dict(line._asdict(), id=eid, asset_id=aid, index=0, occurrence=occ,
                                 link=link, role="support"))
                check_identity(rev.build, rows[-1], True)
                hits.append(dict(seed=line.asset, basis="hybrid", relevance="lookup",
                                 path=[dict(id=aid, via="DIRECT", evidence=[eid])]))
            version, digest = rev.sources["book"]
            result = dict(status="sources", scope=rev.scope, edition=rev.edition, generation=rev.generation,
                          build=rev.build, candidates=list(case.expected), evidence=rows, hits=hits,
                          sources=dict(book=dict(version=version, sha256=digest)))
            self.assertEqual(grade(case, result, indexed=True)["matched"], not swap)
