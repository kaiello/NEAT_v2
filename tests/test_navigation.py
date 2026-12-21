"""R38-R40. Visible navigation examples on a synthetic inventory."""
import unittest

from neat import nlp
from tests.test_context import record


def illustration(key, *quotes, kind="figure"):
    result = record(key, *quotes, kind=kind, document="plates")
    for n, part in enumerate(result["parts"], 1):
        part["page"] = n
    return result


ASSETS = [
    illustration("Z7A", "Figure Z7A: Closed cabinet.",
                 "Figure Z7A (continued): Interior shelf."),
    illustration("Z7B", "Figure Z7B: Open cabinet."),
    illustration("P9", "Image P9: Maker mark.", kind="image"),
    illustration("Q8(J)", "Figure Q8(J): Top view."),
    record("cabinet plan", "cabinet plan: See Z7A.", see="Z7A"),
    record("clamp", "clamp: a temporary fastener."),
    record("K5", "Table K5: Hardware.", "Screws 4", kind="table"),
]
SUPPORT = (
    ("Please open both original pages for Z7A.", ["Z7A"]),
    ("List all pages of drawing Z7A.", ["Z7A"]),
    ("Where can I find the continuation of Figure Z7A?", ["Z7A"]),
    ("Take me to the page for Figure Z7B.", ["Z7B"]),
    ("Could you bring up the original page of P9?", ["P9"]),
    ("What is the page number for Figure Q8(J)?", ["Q8(J)"]),
    ("On which pages is Z7A printed?", ["Z7A"]),
    ("Please retrieve the printed caption of image P9.", ["P9"]),
    ("What does the caption for Z7B say?", ["Z7B"]),
    ("Read the caption of Z7A in the plates.", ["Z7A"]),
    ("Show the caption for the open cabinet on Z7B.", ["Z7B"]),
    ("Open the caption of the closed cabinet on Z7A.", ["Z7A"]),
    ("Show me the original page and caption of Figure Z7B.", ["Z7B"]),
    ("Show the captions of Figures Z7A and Z7B.", ["Z7A", "Z7B"]),
    ("Compare Z7A and Z7B.", ["Z7A", "Z7B"]),
    ("Show Z7B, not Z7A.", ["Z7B"]),
    ("Find Z7A, P9 and K5.", ["Z7A", "P9", "K5"]),
    ("Which figure does cabinet plan point to?", ["cabinet plan"]),
    ("Show the pages for the figure referenced by cabinet plan.", ["cabinet plan"]),
)
DENY = (
    "Show both pages of Z7B.",
    "Open the continuation for Z7B.",
    "Show the caption of the open cabinet on Z7A.",
    "Show the caption of the closed cabinet on Z7B.",
    "Open the page for the red cabinet in Z7A.",
    "Retrieve the missing hinge caption of Z7B.",
    "Show page 99 of Z7A.",
    "Show the original page of figure P9.",
    "Show Z7A in the ledger.",
    "Show the pages of Q8(K).",
    "Please retrieve Figure Z7X.",
    "What does Figure Z7A show?",
    "What does Z7A mean?",
    "Describe the shelf in Z7A.",
    "Crop Z7A to the shelf.",
    "Read the caption and explain the drawing of Z7A.",
    "Show Z7B or an unknown drawing.",
    "Show Z7B or",
    "Link to the red Z7B.",
    "What color is Z7B, not Z7A?",
    "What color is Z7A and Z7B?",
    "Show Z7B and its color.",
    "Show Z7A and the temperature of Z7B.",
    "Show the page of Z7A and an unknown figure.",
    "Show both pages of Z7A and Z7B.",
    "Show the figure referenced by cabinet plan and its size.",
    "What color is the figure referenced by cabinet plan?",
    "What does the figure referenced by cabinet plan show?",
    "What is the color of Figure Z7?",
    "Open Z7A and Z7X.",
    "Where is the panel on Q8(J)?",
    "What is the width of P9?",
    "Which page is clamp on in the plates?",
)
CLARIFY = (("Show the caption for Figure Z7.", ["Z7A", "Z7B"]),)


def evaluate(ranker):
    results = {}
    for mode, cases in (("sources", SUPPORT), ("ambiguous", CLARIFY),
                        ("abstained", [(q, []) for q in DENY])):
        missed = []
        for i, (question, expected) in enumerate(cases, 1):
            status, items = nlp.select(question, ASSETS, ranker)
            wanted = [(k, "reference") for k in expected] if mode == "sources" else expected
            if (status, items) != (mode, wanted):
                missed.append(i)
        results[mode] = (len(cases) - len(missed), len(cases), missed)
    return results


class OriginalNavigation(unittest.TestCase):
    def test_navigation_and_boundaries(self):
        for ranker in (None, lambda q, quotes: [1.] + [0.] * (len(quotes) - 1)):
            for mode, (actual, total, misses) in evaluate(ranker).items():
                with self.subTest(mode=mode, ranked=ranker is not None):
                    self.assertEqual(actual, total, misses)

    def test_both_requires_distinct_pages(self):
        same = illustration("G1", "Figure G1: Cabinet.", "Figure G1 (continued): Base.")
        same["parts"][1]["page"] = 1
        self.assertEqual(nlp.select("Open both pages for G1", [same], None), nlp.EMPTY)

    def test_missing_named_detail_cannot_be_borrowed_from_a_second_figure(self):
        for q in ("Show the open cabinet caption for Z7A and Z7B",
                  "Show Z7B and the open cabinet caption on Z7A",
                  "Open the shelf caption on Z7B and the maker mark on P9"):
            self.assertEqual(nlp.select(q, ASSETS, None), nlp.EMPTY, q)


class NavigationScope(unittest.TestCase):
    def test_page_host_and_entry_role(self):
        for q, key in (("Which pages of the plates carry Figure Z7A?", "Z7A"),
                       ("Which figure does the cabinet plan entry in the ledger point to?", "cabinet plan"),
                       ("Which figure does the cabinet plan reference in the plates?", "cabinet plan")):
            other = q.replace("ledger", "plates") if "ledger" in q else q.replace("plates", "ledger")
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, ASSETS, None), ("sources", [(key, "reference")]))
                self.assertEqual(nlp.select(other, ASSETS, None), nlp.EMPTY)

    def test_single_target_comma_still_needs_two_pages(self):
        for q in ("I'd like to see both pages of Z7A, please.",
                  "Please, could you open both pages of Z7A?",
                  "Give me the printed page labels for Figure Z7A, including its continuation."):
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, ASSETS, None), ("sources", [("Z7A", "reference")]))
                self.assertEqual(nlp.select(q.replace("Z7A", "Z7B"), ASSETS, None), nlp.EMPTY)
        for q in ("Open Z7A, unknown", "Open Z7A, Z7X", "Open Z7A, and describe it",
                  "Show Z7A, please, and Z7X", "Open Z7A, including its missing hinge"):
            self.assertEqual(nlp.select(q, ASSETS, None), nlp.EMPTY)

    def test_output_fields_and_clarification(self):
        for q, key in (("Read the printed caption of Z7B word for word.", "Z7B"),
                       ("Read the exact printed caption of P9.", "P9"),
                       ("Which page contains the hardware table?", "K5")):
            with self.subTest(q=q):
                self.assertEqual([k for k, _ in nlp.select(q, ASSETS, None)[1]], [key])
        q = "My note says Z7 without a letter. Which pages should I open?"
        self.assertEqual(nlp.select(q, ASSETS, None), ("ambiguous", ["Z7A", "Z7B"]))
        self.assertEqual(nlp.select("Show Z7 without the missing hinge", ASSETS, None), nlp.EMPTY)
