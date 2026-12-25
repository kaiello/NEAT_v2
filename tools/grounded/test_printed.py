"""R71. Independent printed evidence and operation checks for a print shop."""
from unittest import TestCase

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
    def test_competing_opening_is_independent_of_nomination_or_order(self):
        other = record("manual", "folio", "figure", "Fig. F6: Ink well.")
        for data in ([other, MAPS[0]], [MAPS[0], other]):
            self.check(data, "Show figure F6", [("abstained", ())], ["F6"])
        for title in ("Figure G1.2: North booth.", "Table G1: North booth."):
            wrong = record("manual", "G1", "figure", title)
            self.check([wrong], "Show figure G1", [("abstained", ())])

    def test_definition_heading_does_not_inherit_an_opaque_key(self):
        for q in ("Open definition awl", "What is awl?", "Find awl from the guide"):
            self.check(TOOLS[:1], q, [("abstained", ())])

    def test_document_and_role_restrictions_survive_shortcuts(self):
        self.check(MAPS, "Open figure F6 from the guide", [("sources", ("F6",))])
        self.check(MAPS, "Find figure F6 from the manual", [("abstained", ())], ["F6"])
        self.check(FEES, "Show table T8 and figure F6", [("abstained", ())])
        for q in ("Show me the difference between 15 and 6", "Find the sum for nine and twelve",
                  "Locate 48 divided by 2", "Show 39 less 8"):
            with self.subTest(q=q):
                self.assertFalse(policy.permitted(q, inventory=nlp.Inventory(FEES)))

    def test_entire_request_used_as_a_catalog_key_still_needs_the_type(self):
        for kind, quote in (("text", "Weights by row."), ("definition", "Table T8: A nickname.")):
            other = record("guide", "table T8", kind, quote)
            self.check([other], "Open table T8", [("abstained", ())])

    def test_proposal_must_match_the_actual_named_object(self):
        from tools.grounded.printed import admit
        from tools.indexed.selection import Pick
        for item, text in ((MAPS[0], "show figure f7"), (FEES[1], "open table t9"),
                           (TOOLS[1], "find definition needle")):
            inv = nlp.Inventory([item])
            pick = Pick(item["key"], (item["parts"][0]["id"],))
            for inherited in (True, False):
                with self.subTest(text=text, inherited=inherited):
                    self.assertEqual(admit(text, inv, {pick.key}, ("sources", [pick]),
                                           inherited=inherited), nlp.EMPTY)

    def test_typed_word_is_not_descriptive_and_untyped_code_needs_unique_kind(self):
        other = record("manual", "sheet", "figure", "Figure Oak: Pin rack.")
        red = record("guide", "F6", "figure", "Figure F6: Oak.")
        table = record("manual", "fees", "table", "Table F6: Costs.")
        for ranked in (["F6"], ["F6", "sheet"]):
            self.check([red, other], "Show figure Oak", [("abstained", ())], ranked)
        self.check([red, table], "Open F6", [("abstained", ())])
        self.check([red, table], "Show figure F6", [("sources", ("F6",))])
        self.check([red, table], "Open table F6", [("sources", ("fees",))])

    def test_arithmetic_inflection_independent_of_digit_notation(self):
        for q in ("Find thirty less fifteen", "Find the differences between eleven and fifteen",
                  "Find the result of adding fifty to one"):
            with self.subTest(q=q):
                self.assertFalse(policy.permitted(q, inventory=nlp.Inventory(FEES)))

    def test_printed_title_is_checked_before_admission(self):
        from tools.grounded.printed import admit
        from tools.indexed.selection import Pick
        pick = Pick("T8", ("guide-T8",))
        self.assertEqual(admit("where is the table of binding fees", nlp.Inventory(FEES),
                               {"T8", "paper"}, ("sources", [pick]), inherited=False), nlp.EMPTY)
