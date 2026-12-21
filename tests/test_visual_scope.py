"""R38/R39. Additional boundary checks observed during development."""
import unittest

from neat import nlp
from tests.test_navigation import ASSETS, illustration


class NavigationBoundaries(unittest.TestCase):
    def test_no_unqualified_property_or_unbound_comparison(self):
        for q in ("What color does cabinet plan point to?",
                  "What color is in figure Z7?",
                  "Which figure does cabinet plan reference and what color is it?",
                  "Show the purple cabinet that cabinet plan points to.",
                  "Show the continuation of the figure cabinet plan references and its weight.",
                  "What kind of finish does the figure linked by cabinet plan have?",
                  "Show both pages of the drawing referenced by clamp."):
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, ASSETS, None), nlp.EMPTY)

    def test_the_two_directions_of_an_explicit_reference(self):
        for q in ("Show both pages of the figure that cabinet plan references.",
                  "Show the continuation of the figure referenced by cabinet plan.",
                  "Where does the ledger's cabinet plan entry point in the plates?"):
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, ASSETS, None),
                                 ("sources", [("cabinet plan", "reference")]))

    def test_number_in_caption_is_not_a_locator(self):
        data = [illustration("R2", "Figure R2: Shelf 99.")]
        self.assertEqual(nlp.select("Show page 99 of R2.", data, None), nlp.EMPTY)
        self.assertEqual(nlp.select("Show the caption for shelf 99 on R2.", data, None),
                         ("sources", [("R2", "reference")]))
