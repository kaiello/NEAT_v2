"""Visible, post-inspection language checks. Keep modifiers outside request words."""
import unittest

from neat import nlp
from tests.test_visual_completeness import INDEX
from tests.test_navigation import illustration


class NavigationLanguage(unittest.TestCase):
    def test_command_words_only_qualify_the_requested_output(self):
        for command in ("I'd like", "I need", "Could you read back", "Please return",
                        "I want to see", "Can you show me"):
            for asset in ("P9", "Z7B", "Q8(J)"):
                base = f"{command} the exact caption for {asset}"
                with self.subTest(command=command, asset=asset):
                    self.assertEqual(nlp.select(base, INDEX, None), ("sources", [(asset, "reference")]))
                    self.assertEqual(nlp.select(base + " and the exact depth of the groove", INDEX, None),
                                     nlp.EMPTY)

    def test_page_language_with_explicit_and_absent_fields(self):
        data = [illustration("S8", "Figure S8: Metal tray.")]
        part = data[0]["parts"][0]
        for q in ("What is the physical PDF page number for S8?",
                  "Which viewer page contains the caption for S8?"):
            self.assertEqual(nlp.select(q, data, None), ("sources", [("S8", "reference")]))
        q = "Give me the printed page label of S8"
        part["label"] = None
        self.assertEqual(nlp.select(q, data, None), nlp.EMPTY)
        part["label"] = "S-4"
        self.assertEqual(nlp.select(q, data, None), ("sources", [("S8", "reference")]))
        for q in ("Give me the printed page label of S8 and the tray's red label.",
                  "Show the caption of S8 on page 17.", "Show me the original price of S8."):
            self.assertEqual(nlp.select(q, data, None), nlp.EMPTY)

    def test_navigation_verbs_retain_the_same_reference_path(self):
        for command in ("Follow", "Go to", "Show", "Open"):
            q = f"{command} the cabinet plan reference to the drawing."
            self.assertEqual(nlp.select(q, INDEX, None), ("sources", [("cabinet plan", "reference")]))
            self.assertEqual(nlp.select(q[:-1] + " and its unknown dimensions.", INDEX, None), nlp.EMPTY)
        self.assertEqual(nlp.select("Follow the clamp reference to the drawing.", INDEX, None), nlp.EMPTY)
