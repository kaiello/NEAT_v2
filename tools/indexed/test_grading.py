"""R71. Public controls for scoring Search independent of reader projection."""
import unittest

from .grading import Case, Line, grade


SEE = Line("lock", "definition", "manual", 1, "i", 2, "lock: See F5.")
FIG = Line("F5", "figure", "manual", 2, "ii", 1, "Figure F5: Lock lever.")
MORE = Line("F5", "figure", "manual", 3, "iii", 1, "Figure F5 (continued): Pin.")
LOCK = Case("lock", "support", ("lock",), (("lock", "F5"),), (SEE, FIG), (MORE,))


def row(line, eid, role="support"):
    return dict(line._asdict(), id=eid, link="/" + eid, asset_id="id-" + line.asset, role=role)


def step(key, *ids):
    return dict(id="id-" + key, evidence=list(ids))


class Grading(unittest.TestCase):
    def setUp(self):
        self.result = dict(status="verified", candidates=["lock"],
                           path=[step("lock", "s"), step("F5", "f", "m")],
                           evidence=[row(SEE, "s"), row(FIG, "f"), row(MORE, "m", "context")])

    def test_truth_is_bound_to_each_case_and_context_is_optional(self):
        wrong = LOCK._replace(required=(SEE, FIG._replace(page=9)))
        self.assertEqual([grade(c, self.result)["matched"] for c in (wrong, LOCK)], [False, True])
        self.assertEqual(grade(LOCK, self.result)["context"], 1)
        self.result["evidence"].pop()
        self.result["path"][-1]["evidence"].pop()
        result = grade(LOCK, self.result)
        self.assertTrue(result["matched"])
        self.assertEqual((result["context"], result["missing"], result["surplus"]), (0, 0, 0))

    def test_reversed_path_or_evidence_is_wrong_even_with_identical_sets(self):
        for field in ("path", "evidence"):
            result = grade(LOCK, dict(self.result, **{field: self.result[field][::-1]}))
            self.assertFalse(result["matched"])
            self.assertEqual((result["missing"], result["surplus"]), (0, 0))

    def test_duplicate_context_and_surplus_link(self):
        rows = self.result["evidence"] + [row(MORE, "dup", "context"), row(FIG._replace(line=9), "z")]
        result = grade(LOCK, dict(self.result, evidence=rows))
        self.assertFalse(result["matched"])
        self.assertEqual((result["context"], result["missing"], result["surplus"]), (1, 0, 2))

    def test_legacy_path_and_explicit_roles(self):
        self.result["evidence"][2]["role"] = "support"
        self.assertFalse(grade(LOCK, self.result)["matched"])
        for item in self.result["evidence"]:
            del item["role"], item["asset_id"]
        self.assertTrue(grade(LOCK, self.result)["matched"])
        self.result["path"][0]["evidence"] = ["f"]
        self.assertFalse(grade(LOCK, self.result)["matched"])

    def test_each_typed_locator_field_and_link_matters(self):
        for key, value in dict(kind="image", document="other", page=1, label="2", line=2,
                               quote="lever", method="ocr", asset="F6", link="",
                               asset_id="id-other").items():
            with self.subTest(key=key):
                first, figure, last = self.result["evidence"]
                bad = dict(self.result, evidence=[first, dict(figure, **{key: value}), last])
                self.assertFalse(grade(LOCK, bad)["matched"])

    def test_multi_hit_order_and_related_disposition(self):
        case = Case("both", "support", ("lock", "F5"), (("lock", "F5"), ("F5",)), (SEE, FIG, MORE))
        hits = [dict(seed=k, relevance="lookup", path=self.result["path"][i:])
                for i, k in enumerate(case.expected)]
        self.result["evidence"][-1]["role"] = "support"
        result = dict(status="sources", candidates=list(case.expected), hits=hits,
                      evidence=self.result["evidence"])
        self.assertTrue(grade(case, result)["matched"])
        self.assertFalse(grade(case, dict(result, hits=hits[::-1]))["matched"])
        self.assertFalse(grade(case, dict(result, candidates=["F5", "lock"]))["matched"])
        hits[-1]["relevance"] = "related"
        result["status"] = "candidates"
        score = grade(case, result)
        self.assertEqual(score["disposition"], "related")
        self.assertFalse(score["matched"])
        self.assertFalse(grade(case, dict(result, status="sources"))["matched"])

    def test_clarification_and_abstention_are_link_free_and_distinct(self):
        tie = Case("F", "ambiguous", ("F1", "F2"))
        refuse = Case("missing", "abstain", ())
        choices = dict(status="ambiguous", candidates=["F1", "F2"])
        none = dict(status="abstained")
        for case, good, bad in ((tie, choices, none), (refuse, none, choices)):
            self.assertTrue(grade(case, good)["matched"])
            self.assertFalse(grade(case, bad)["matched"])
            self.assertFalse(grade(case, dict(good, evidence=[row(FIG, "f")]))["matched"])
        self.assertFalse(grade(tie, dict(choices, candidates=["F2", "F1"]))["matched"])

    def test_legacy_rows_cannot_stand_in_for_indexed_metadata(self):
        for item in self.result["evidence"]:
            del item["role"], item["asset_id"]
        self.assertTrue(grade(LOCK, self.result)["matched"])
        outcome = grade(LOCK, self.result, indexed=True)
        self.assertFalse(outcome["typed"])
        self.assertFalse(outcome["matched"])

    def test_distinct_segments_on_the_same_page(self):
        from neat import core
        from .check import check_identity
        from tools.etl.hybrid.test_import import fixture, project

        index, occurrences, _ = project(fixture())
        red, blue = index["assets"][-2:]
        p, = red["parts"]
        row = dict(p, asset_id=red["id"], asset=red["key"], kind="figure",
                   occurrence=occurrences[p["id"]])
        check_identity(index["build"], row, True)
        with self.assertRaises(ValueError):
            check_identity(index["build"], dict(row, id=blue["parts"][0]["id"]), True)
