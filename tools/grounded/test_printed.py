"""R71. Independent printed evidence and operation checks for a print shop."""
from unittest import TestCase, main

from neat import nlp
from tools.grounded import policy


def record(doc, key, kind, text):
    role = "passage" if kind == "definition" else "caption"
    part = dict(id=doc + "-" + key, page=1, role=role, quote=text)
    return dict(document=doc, key=key, kind=kind, parts=[part])


FEES = [
    record("guide", "T8", "table", "Table T9: Paper weights."),
    record("manual", "paper", "table", "Table T8: Binding fees."),
]
MAPS = [
    record("guide", "F6", "figure", "Figure F6: Screen frame."),
    record("manual", "plan", "figure", "Figure F6: Tray stand."),
]
TOOLS = [
    record("guide", "awl", "definition", "needle: A tool for stitching covers."),
    record("manual", "pouch", "definition", "awl: A tool for punching holes."),
]
CASES = [
    record("guide", "box", "definition", "brush box: A case for carrying brushes."),
    record("manual", "tin", "definition", "travel tin: A case for carrying the brushes outdoors."),
]
WHEN = "What do you call a case used to carry brushes?"


class PrintedEvidence(TestCase):
    def check(self, assets, question, expected, nominees=None):
        ranked = nominees if nominees is not None else [a["key"] for a in assets]
        status, picks = policy.select(question, assets, ranked)
        keys = tuple(p if isinstance(p, str) else p.key for p in picks)
        self.assertIn((status, keys), expected, question)

    def test_requested_id_against_opening_caption(self):
        stop = ("abstained", ())
        self.check(FEES, "Show table T8.", [stop, ("sources", ("paper",))])
        self.check(FEES, "Open table T8 in the guide.", [stop])
        self.check(FEES, "Where is table T8?", [stop], ["T8"])
        self.check(FEES, "Open table T9.", [("sources", ("T8",))])
        # There is no edition witness in these records.
        self.check(FEES, "Show table T8 from the manual, edition r7.", [stop])

    def test_duplicate_printed_id(self):
        stop = ("abstained", ())
        self.check(MAPS, "Find figure F6.", [stop, ("ambiguous", ("F6", "plan"))])
        self.check(MAPS, "Show drawing F6.", [stop], ["F6"])
        self.check(MAPS, "Open figure F6 from the appendix.", [stop])
        self.check(MAPS[:1], "Show figure F6.", [("sources", ("F6",))])

    def test_catalog_term_must_have_printed_headword(self):
        self.check(TOOLS[:1], "Find the definition of awl.", [("abstained", ())])
        self.check(TOOLS, "How does the manual define awl?", [("sources", ("pouch",))])

    def test_article_competition(self):
        self.check(CASES[:1], WHEN, [("sources", ("box",))])
        self.check(CASES, WHEN, [("abstained", ())], ["box"])
        reverse = [CASES[0], record("manual", "rack", "definition",
                                   "rack: A case used to carry the brushes at night.")]
        self.check(reverse, "What is the name for a case for carrying brushes?",
                   [("abstained", ())])

    def test_operation_before_any_nomination(self):
        for q in ("Find the difference between 42 and 17.", "Show me 42 minus 17."):
            self.assertFalse(policy.permitted(q, inventory=nlp.Inventory(FEES)), q)


if __name__ == "__main__":
    main()
