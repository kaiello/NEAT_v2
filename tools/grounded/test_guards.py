"""R34–39, R71. Independent rejection classes and nearby public controls."""
from collections import Counter
from unittest import TestCase
from unittest.mock import Mock

from neat import core, handlers
from neat.local_client import ask
from tools.indexed.reader import Reader
from . import policy, reader
from .test_policy import item
from .theatre import QUESTIONS


class Guards(TestCase):
    def test_right_is_not_a_place_type(self):
        for head in ("angle", "time", "temperature", "rate", "level"):
            a = item("a", "text", "The wheel turns at the right " + head + ".")
            self.assertEqual(policy.select("Where does the wheel turn?", [a], ["a"]), ("abstained", []))
        a = item("a", "text", "The bus stops at the east gate.")
        q = "Where does the bus stop?"
        self.assertEqual(policy.select(q, [a], ["a"])[0], "sources")
        b = item("b", "text", "The bus stops by platform 6.")
        self.assertEqual(policy.select(q, [a, b], ["a"]), ("abstained", []))

    def test_competition_is_broader_than_slot_acceptance(self):
        q = "When does the ferry leave on Mondays?"
        a = item("a", "text", "The ferry leaves at sunrise on Mondays.")
        self.assertEqual(policy.select(q, [a], ["a"])[0], "sources")
        for time in ("03:15", "quarter to six", "nightfall", "one", "dawn"):
            b = item("b", "text", f"The ferry leaves at {time} on Mondays.")
            for ranked in (["a", "b"], ["a"]):
                self.assertEqual(policy.select(q, [a, b], ranked), ("abstained", []))

    def test_reordered_rival_with_unfamiliar_value_vetoes_the_slot(self):
        a = item("a", "text", "The store closes at noon on Fridays.")
        for rival in ("On Fridays the store closes at four.", "The store closes at 1:30 every Friday."):
            b = item("b", "text", rival)
            self.assertEqual(policy.select("When does the store close on Fridays?", [a, b], ["a"]),
                             ("abstained", []))

    def test_article_and_owner_win_over_rank_and_reduction(self):
        a = dict(item("record:1", "definition", "The Crown: A concert hall."), document="guide")
        b = dict(item("record:2", "definition", "Crown: A headpiece."), document="manual")
        for q in ("What does The Crown mean?", "What is the definition of The Crown?",
                  "How does the guide define The Crown?"):
            status, picks = policy.select(q, [a, b], ["record:2", "record:1"])
            self.assertEqual((status, [p.key for p in picks]), ("sources", ["record:1"]))
            self.assertEqual(policy.select(q, [a, b], ["record:2"]), ("abstained", []))
        for q in ("How does the manual define The Crown?", "How does the atlas define Crown?"):
            self.assertEqual(policy.select(q, [a, b], ["record:2", "record:1"]), ("abstained", []))

    def test_shorter_catalog_key_does_not_override_printed_name(self):
        data = [item("rec", "definition", "The Elm: An arts journal."),
                item("elm", "definition", "Elm: A tree.")]
        for q in ("What is The Elm?", "Show the definition for The Elm", "Show The Elm entry"):
            status, picks = policy.select(q, data, ["elm", "rec"])
            self.assertEqual((status, [p.key for p in picks]), ("sources", ["rec"]), q)
            self.assertEqual(policy.select(q, data, ["elm"]), ("abstained", []))
        self.assertEqual(policy.select("What's The Elm for?", data, ["elm", "rec"]), ("abstained", []))
        for q in ("Locate The Elm", "Open the definition The Elm", "Open The Elm in the notes"):
            self.assertEqual(policy.select(q, data, ["elm"]), ("abstained", []))

    def test_unsupported_detail_cannot_inherit_navigation(self):
        data = [item("V9", "figure", "Figure V9: Roof."), item("X2", "table", "Table X2: Costs."),
                item("Oak", "figure", "Figure Oak: Site plan.")]
        for q in ("Which figure contains V9?", "Which figure has V9?", "Which table lists X2?",
                  "Show X2 row", "Show the row in X2", "Which figure contains Oak?",
                  "Show the entry in table X2", "Show the drawing with V9", "Show the drawing of V9",
                  "Show the value in table X2", "Show me the second cell of X2"):
            self.assertEqual(policy.select(q, data, ["V9", "X2", "Oak"]), ("abstained", []), q)
        self.assertEqual(policy.select("Show figure V9", data, ["V9"])[0], "sources")


def runtime():
    adapter = Mock()
    head = dict(scope="test", edition="r1", generation=1, build="b"*64,
                access=dict(read=["reader", "limited"], source=["reader"]))
    head["ticket"] = core.identify("ticket", head)
    adapter.current.return_value = head.copy()
    adapter.engine.head = head
    adapter.engine.inventory.by_lower = {"v9": None}
    adapter.engine.inventory.families = {}
    adapter.engine.inventory.prefix = {}
    base = handlers.Runtime(None, "test", None, "local", "local", indexed=Reader(adapter))
    return base, adapter


class Screen(TestCase):
    def test_only_positive_request_classes_reach_discovery(self):
        base, adapter = runtime()
        rt = reader.enable(base)
        for q in [q for q, status, _ in QUESTIONS if status == "blocked"] + [
                "Is the door closed in V9?", "Trace the outline in V9", "What is shown in V9?",
                "Size a pump for the pool", "Suggest the correct current", "How should we wire the lights?",
                "Show me if the handle in V9 is bent", "Where is the damage in V9?",
                "What is 5 * 6?", "What is the correct motor size?", "Where should I attach a fixture?",
                "Can you show me why V9 failed?", "Show me how the relay works", "Find V9 and provide installation instructions",
                "Show a diagram depicting V9", "Open V9 and work out the distance", "Which photo includes V9?", "Show the row in X2"]:
            self.assertEqual(ask(rt, q), dict(status="abstained"), q)
        adapter.engine.nominate.assert_not_called()
        adapter.snapshot.assert_not_called()
        adapter.path.assert_not_called()

    def test_counts_are_internal_and_separate_qualified_rejection(self):
        base, adapter = runtime()
        counts = Counter()
        rt = reader.enable(base, counts=counts)
        data = [item("V9", "figure", "Figure V9: Roof.")]
        adapter.engine.inventory.assets = data
        adapter.snapshot.return_value = dict(assets=data)
        adapter.engine.nominate.return_value = ["V9"]
        adapter.path.return_value = ("abstained", [], [])
        self.assertEqual(ask(rt, "V9", who="limited"), dict(status="withheld"))
        self.assertFalse(counts)
        for q in ("Trace V9", "Find broken gears", "V9"):
            self.assertEqual(ask(rt, q), dict(status="abstained"))
        self.assertEqual(+counts, Counter(screened=1, nominations=2, nominees=2, selected=1,
                                          no_witness=1, route_rejected=1))
