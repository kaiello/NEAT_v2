"""R71. Fresh witnesses, omitted competitors and pre-discovery controls."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import Mock

from neat import core, handlers
from neat.local_client import ask
from tools.indexed.reader import Reader
from . import policy, reader


def item(key, kind, line):
    role = "passage" if kind in ("text", "definition") else "caption"
    return dict(key=key, kind=kind, document="notes", parts=[dict(id=key+"-p", page=1, role=role, quote=line)])


class Witness(TestCase):
    def setUp(self):
        self.assets = [
            item("entry:1", "definition", "paper crane: A bird made of folded paper."),
            item("entry:2", "definition", "paper flower: A bloom for decorating gifts."),
            item("F9", "figure", "Figure F9: Panel below the handle."),
            item("T2", "table", "Table T2: Materials by color."),
            item("note", "text", "The store opens at noon on Fridays."),
        ]

    def resolve(self, q, keys=None):
        status, picks = policy.select(q, self.assets, keys if keys is not None else [a["key"] for a in self.assets])
        return status, [p if isinstance(p, str) else p.key for p in picks]

    def test_printed_title_and_description_preserve_owner(self):
        for q in ("What does paper crane mean?", "What do you call a bird made of folded paper?",
                  "Could you give me the definition of a paper crane?"):
            self.assertEqual(self.resolve(q), ("sources", ["entry:1"]))
            self.assertEqual(self.resolve(q, ["entry:2"]), ("abstained", []))
        self.assertEqual(self.resolve("What is the term for a bloom used to decorate gifts?"),
                         ("sources", ["entry:2"]))
        self.assertEqual(self.resolve("Definitions of paper flower and paper crane"),
                         ("sources", ["entry:2", "entry:1"]))

    def test_full_inventory_veto_and_no_elimination_by_priority(self):
        self.assets.append(item("entry:3", "definition", "paper crane: A folded badge."))
        q = "What does paper crane mean?"
        self.assertEqual(self.resolve(q), ("ambiguous", ["entry:1", "entry:3"]))
        self.assertEqual(self.resolve(q, ["entry:1"]), ("abstained", []))
        self.assertEqual(self.resolve(q, ["entry:1", "note", "F9", "T2", "entry:2", "unknown"]),
                         ("abstained", []))

    def test_captions_and_explicit_time_slot(self):
        for q, key in (("Where is the table of materials by color?", "T2"),
                       ("Which drawing shows the panel below the handle?", "F9"),
                       ("When does the store open on Friday?", "note")):
            self.assertEqual(self.resolve(q), ("sources", [key]))
        for q in ("Where is the table of color by materials?", "How many materials in T2?",
                  "Which drawing shows the handle below the panel?", "What does F9 mean?",
                  "When does the store close on Friday?", "When does the store open on Tuesday?",
                  "What is the price of a paper crane?", "What does a red paper crane mean?",
                  "Definitions of paper flower and silk crane", "What do you call a bird made of steel?"):
            self.assertEqual(self.resolve(q), ("abstained", []), q)

    def test_printed_names_and_codes_on_opaque_owners(self):
        self.assets.extend([item("def:3", "definition", "leaf frame. A border of leaves."),
                            item("catalog:4", "figure", "Figure G2.3: Leaf border.")])
        self.assertEqual(self.resolve("What does leaf frame mean?"), ("sources", ["def:3"]))
        self.assertEqual(self.resolve("Which term means a border of leaves?"), ("sources", ["def:3"]))
        self.assertEqual(self.resolve("Where is figure G2.3?"), ("sources", ["catalog:4"]))
        self.assertEqual(self.resolve("Where is figure G2?"), ("abstained", []))
        self.assertEqual(self.resolve("Where is table G2.3?"), ("abstained", []))

    def test_code_is_navigation_and_continuations_must_name_the_same_object(self):
        sheet = item("opaque", "figure", "Figure C2.1: Cover.")
        self.assets.append(sheet)
        q = "Where is figure C2.1?"
        self.assertEqual(self.resolve(q), ("sources", ["opaque"]))
        self.assertEqual(self.resolve("Which drawing shows C2.1?"), ("abstained", []))
        sheet["parts"].append(dict(id="second", page=2, role="continuation",
                                   quote="Figure C2.2 (continued): Cover."))
        self.assertEqual(self.resolve(q), ("abstained", []))

    def test_omitted_partial_or_continued_competitor(self):
        q = "Which illustration shows the panel below the handle?"
        second = item("F8", "figure", "Figure F8: Panel below the handle at night.")
        self.assets.append(second)
        self.assertEqual(self.resolve(q, ["F9"]), ("abstained", []))
        second["parts"][0]["quote"] = "Figure F8: Case."
        second["parts"].append(dict(id="F8-c", page=2, role="continuation",
                                    quote="Figure F8 (continued): Panel below the handle."))
        self.assertEqual(self.resolve(q, ["F9"]), ("abstained", []))
        d = item("entry:4", "definition", "folded note: A bird made of folded paper.")
        d["parts"].append(dict(id="other", page=2, role="passage", quote="Only for holidays."))
        self.assets.append(d)
        self.assertEqual(self.resolve("What do you call a bird made of folded paper?", ["entry:1"]),
                         ("abstained", []))

    def test_single_letter_qualifiers_remain_content(self):
        self.assets[-1] = item("T5", "table", "Table T5: Gate A dimensions.")
        for q in ("Which drawing shows panel A below the handle?", "Where is the table of gate dimensions?"):
            self.assertEqual(self.resolve(q), ("abstained", []))

    def test_no_location_from_an_arbitrary_preposition(self):
        for tail in ("in July", "at noon on Friday", "in silence", "at the weekend"):
            self.assets[-1] = item("note", "text", f"The parade starts {tail}.")
            self.assertEqual(self.resolve("Where does the parade start?"), ("abstained", []))

    def test_no_time_inferred_from_adjacent_words(self):
        for line in ("The store opens on Fridays.", "The store opens at the corner on Fridays.",
                     "The store never opens at noon on Fridays.", "The store opens at noon on Fridays if requested."):
            self.assets[-1] = item("note", "text", line)
            self.assertEqual(self.resolve("When does the store open on Friday?"), ("abstained", []))


class Policy(TestCase):
    def setUp(self):
        self.adapter = Mock()
        head = dict(scope="test", edition="r1", generation=1, build="b"*64,
                    access=dict(read=["reader", "limited"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        self.adapter.current.return_value = head.copy()
        self.adapter.engine.head = head
        base = handlers.Runtime(None, "test", None, "local", "local", indexed=Reader(self.adapter))
        self.rt = reader.enable(base)
        self.assertIs(type(base.indexed), Reader)

    def test_preflight(self):
        for q in ("Compute the stress on the pin", "Can you design a mounting plate?",
                  "Interpret Figure X7", "What does the drawing X7 mean?",
                  "Show X7 and calculate the area", "Please write code to draw a pin.",
                  "How do I configure the motor?", "Recommend a safe speed", "Diagnose the fault",
                  "Build a circuit", "Propose an electrical circuit", "What size motor should I use?"):
            self.assertEqual(ask(self.rt, q), dict(status="abstained"), q)
        for kw in (dict(who="limited"), dict(edition="r2"), dict(generation=2)):
            self.assertEqual(ask(self.rt, "Compute the area", **kw), dict(status="withheld"))
        self.assertEqual(ask(replace(self.rt, scope="other"), "paper crane"), dict(status="withheld"))
        self.assertEqual(ask(self.rt, "paper crane", grounded=True), dict(status="invalid"))
        self.adapter.engine.nominate.assert_not_called()
        self.adapter.snapshot.assert_not_called()
        self.adapter.path.assert_not_called()

    def test_release_change_after_discovery(self):
        def change(*args, **kwargs):
            self.adapter.current.return_value["generation"] = 2
            return ["entry:1"]

        self.adapter.engine.nominate.side_effect = change
        self.assertEqual(ask(self.rt, "What does paper crane mean?"), dict(status="withheld"))
        self.adapter.snapshot.assert_not_called()
        self.adapter.path.assert_not_called()
