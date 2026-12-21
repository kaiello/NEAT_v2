"""R41. Visible controls for clauses, typed continuations and original fields."""
import unittest

from neat import nlp
from tests.test_navigation import ASSETS, illustration
from tests.test_context import record


INDEX = ASSETS + [
    illustration("W3", "Table W3: Fabric rolls.", "Table W3 (continued): Cloth in stock.", kind="table"),
    record("stock sheet", "stock sheet: See W3.", see="W3"),
]
CASES = [
    ("Show Z7B, not Z7A. What color is it?", None),
    ("Show the original page for cabinet plan and its color.", None),
    ("Open the continuation of Table K5.", None),
    ("Show the page of cabinet plan.", "cabinet plan"),
    ("Show both pages of cabinet plan.", "cabinet plan"),
    ("Take me to the continuation of the cabinet plan.", "cabinet plan"),
    ("Open the continuation of table W3.", "W3"),
    ("Find the continuation for stock sheet.", "stock sheet"),
    ("Show the caption for cabinet plan and guess its height.", None),
    ("List the pages for cabinet plan with the orange back.", None),
    ("Return the page of Z7A rather than Z7B. Is it locked?", None),
    ("Show the continuation of Z7A, not Z7B. What is its use?", None),
    ("Show the original page for Z7B, not Z7A.", "Z7B"),
    ("What is the caption of the second page of K5?", None),
    ("Find the original page of the missing hinge for cabinet plan.", None),
    ("Is there a second page for cabinet plan and what size are the hinges?", None),
    ("Open the caption of W3, not K5. Who designed it?", None),
    ("Show the caption for the shelf on Z7A.", "Z7A"),
    ("Find the caption for the closed cabinet on the continuation of Z7A.", None),
    ("Locate the continuation for the interior shelf on Z7A.", "Z7A"),
]
# Output fields in the published contract. These controls vary the target,
# preserving unsupported modifiers even when an asset ID is a perfect match.
for key in ("Z7B", "P9", "Q8(J)"):
    for noun in ("printed page label", "physical page number", "verbatim caption", "original PDF page"):
        CASES.append((f"Please provide the {noun} for {key}.", key))
        CASES.append((f"Please provide the {noun} for {key} and its missing color.", None))


def score(ranker):
    totals = {"support": [0, 0, []], "abstain": [0, 0, []]}
    for i, (q, key) in enumerate(CASES, 1):
        expected = ("sources", [(key, "reference")]) if key else nlp.EMPTY
        row = totals["support" if key else "abstain"]
        row[1] += 1
        if nlp.select(q, INDEX, ranker) == expected:
            row[0] += 1
        else:
            row[2].append(i)
    return totals


class VisualCompleteness(unittest.TestCase):
    def test_completeness(self):
        for ranker in (None, lambda q, quotes: [1.] + [0.] * (len(quotes) - 1)):
            for mode, (passed, total, missed) in score(ranker).items():
                with self.subTest(mode=mode, ranked=ranker is not None):
                    self.assertEqual(passed, total, missed)

    def test_same_page_row_cannot_be_a_continuation(self):
        table = illustration("V91", "Table V91: Catalog.", "Twill 6", "Canvas 8", kind="table")
        for p in table["parts"]:
            p["page"] = 4
        for q in ("Show the continuation of V91", "Read both pages of V91"):
            self.assertEqual(nlp.select(q, [table], None), nlp.EMPTY)
