"""R07/R13/R71. Exact keys and printed caption IDs are independent witnesses."""
from collections import Counter
from unittest import TestCase

from neat import nlp
from tools.indexed import selection
from . import policy, printed, scope
from .test_scope import _asset


def item(key, kind, line, name="one"):
    a = _asset(name, key, kind, line)
    a["parts"][0]["page"] = 1
    return a


class Navigation(TestCase):
    def test_bound_key_needs_direct_nomination_not_a_suffix(self):
        a = item("text-Z8", "text", "A footpath.")
        b = item("P3", "text", "A tram stop.", "two")
        for question in ("Open text-Z8", "Show text text-Z8", "Find text-z8", "Look up text-Z8"):
            with self.subTest(question=question):
                self.assertIsNone(printed.identity(a))
                result, local = policy.select(question, [a, b], ["P3", "text-Z8"])
                self.assertIn(result, ("verified", "sources"))
                pick, = local
                proof, = scope.witnesses(question, [b, a])
                self.assertTrue(pick.navigation and proof.navigation)
                self.assertEqual((pick.key, proof.key, pick.support, proof.support),
                                 ("text-Z8", "one", ("one-part",), ("one-part",)))
                self.assertEqual(policy.select(question, [a, b], ["P3"]), nlp.EMPTY)
        for q in ("Open Z8", "Find text-Z8 Z8", "Show text text-Z8 Z8", "What is text-Z8?",
                  "Show figure text-Z8", "Open text-Z8 and P3", "Show text-Z8 value", "Show table P3"):
            self.assertEqual(policy.select(q, [a, b], ["P3", "text-Z8"]), nlp.EMPTY, q)
            self.assertFalse(scope.witnesses(q, [a, b]), q)

    def test_competition_and_terminal(self):
        a = item("P3", "text", "Walk along the quay.")
        b = item("P3", "text", "Walk through the park.", "two")
        self.assertEqual({p.key for p in scope.witnesses("Show P3", [a, b])}, {"one", "two"})
        for c in (item("map", "figure", "Figure P3 - Paths", "three"),
                  item("map", "definition", "P3. Routes.", "three"),
                  item("P3", "figure", "Figure P4: Trees.", "three")):
            self.assertFalse(scope.witnesses("Show P3", [b, c, a]))
        for quote in ("P3. (See B2.)", "See B2."):
            self.assertEqual(policy.select("Show P3", [item("P3", "text", quote)], ["P3"]), nlp.EMPTY)

    def test_unverified_visual_and_identity_diagnostics(self):
        counts = Counter()
        for line in ("Figure P4 - Boats", "Small boats", "Figure P3 (continued): A boat"):
            a = item("P3", "figure", line)
            self.assertFalse(scope.witnesses("Show figure P3", [a]))
            self.assertEqual(policy.select("Show figure P3", [a], ["P3"], counts=counts), nlp.EMPTY)
        self.assertEqual(counts["identity_rejected"], 3)
        self.assertFalse(any(counts[k] for k in ("delivered", "nominations", "no_nominees")))

    def test_opening_and_continuation_agree_for_aliases(self):
        for sep in (": ", " - ", " – ", " — ", ". "):
            with self.subTest(sep=sep):
                a = item("summer", "table", "Table T7" + sep + "Summer hours")
                a["parts"].extend([dict(id="row", role="row", quote="Doors 2", page=1),
                                   dict(id="next", role="continuation", page=2,
                                        quote="Table T7 (continued)" + sep + "Sunday hours")])
                for resolve in (lambda: scope.witnesses("Show table T7", [a]),
                                lambda: policy.select("Show table T7", [a], ["summer"])[1]):
                    pick, = resolve()
                    self.assertEqual(pick.support, ("one-part", "next"))
                for line in ("Table T7 - Sunday hours", "Table T7A (continued): Later",
                             "Table T7.2 (continued) - Winter hours"):
                    a["parts"][-1]["quote"] = line
                    self.assertEqual(policy.select("Show table T7", [a], ["summer"]), nlp.EMPTY)
                    self.assertFalse(scope.witnesses("Show table T7", [a]))

    def test_same_caption_for_title_competition_and_whole_pages(self):
        a = item("T7", "table", "Table T7 - Summer hours")
        b = item("T8", "table", "Table T8: Summer hours at weekends", "two")
        q = "Show the table of summer hours"
        self.assertEqual(policy.select(q, [a], ["T7"])[0], "sources")
        self.assertEqual(policy.select(q, [a, b], ["T7"]), nlp.EMPTY)
        a["parts"].append(dict(id="next", role="continuation", page=2,
                               quote="Table T7 (continued) - Sunday hours"))
        result, picks = selection.select("Show both pages of table T7", [a], ["T7"])
        self.assertEqual(result, "sources")
        self.assertEqual(picks[0].support, ("one-part", "next"))

    def test_table_title_cannot_hide_percentage(self):
        for sep in (": ", " - "):
            a = item("T7", "table", "Table T7" + sep + "Percentage")
            a["parts"].append(dict(id="row", role="row", quote="Pins 4", page=1))
            self.assertEqual(selection.select("How many pins in table T7?", [a], ["T7"]), nlp.EMPTY)
