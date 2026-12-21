"""R33-R36 development checks. These questions are visible before implementation."""
import unittest

from neat import nlp


def record(key, *lines, kind="definition", document="ledger", **extra):
    return dict(key=key, kind=kind, document=document, parts=[dict(quote=q) for q in lines], **extra)


INVENTORY = [
    record("tray", "tray: a shallow box for collecting loose type."),
    record("tray rim", "tray rim: a raised edge that stops slugs falling out."),
    record("tray catch", "The tray catch secures the sliding lid on the tray.", kind="text"),
    record("proof cycle", "proof cycle: the interval between setting type and printing a sample."),
    record("proof cycle rapid", "proof cycle rapid: a proof cycle shorter than 7 minutes."),
    record("press slip", "press slip: a count of damaged sheets in a batch."),
    record("return slip", "return slip: a note accompanying returned stock."),
    record("old slip", "old slip: See press slip.", see="press slip"),
    record("print rule", "A proof cycle skips marks smaller than 2 millimeters under the print rule.", kind="text"),
    record("F8", "Figure F8: View of the tray rim from above.", kind="figure", document="atlas"),
    record("F9", "Figure F9: Tray catch in side view.", kind="figure", document="atlas"),
    record("T6", "Table T6: Tray depth by size.", "Size one holds 4 to 8 centimeters.",
           "Size two holds 10 to 15 centimeters.", kind="table"),
    record("T7", "Table T7: Rejected prints by batch.", "Batch one counted 23 sheets across 2 days.",
           "Batch two counted 41 sheets across 3 days.", kind="table"),
    record("T8", "Table T8: Proof cycle durations by plant.", "North plant averages 5 minutes.",
           "East plant averages 8 minutes.", kind="table"),
    record("T9", "Table T9: Tray temperatures at midday.", "A clay tray reached 39 degrees Celsius.",
           "A glass tray reached 27 degrees Celsius.", kind="table"),
]

SUPPORTED = [
    ("What does the term tray mean?", ["tray"]),
    ("What does proof cycle mean?", ["proof cycle"]),
    ("What is a count of damaged sheets in a batch called?", ["press slip"]),
    ("What is the interval between setting type and printing a sample?", ["proof cycle"]),
    ("Which edge of a tray stops slugs falling out?", ["tray rim"]),
    ("What secures the sliding lid on a tray?", ["tray catch"]),
    ("Find the caption for the overhead view of the tray rim.", ["F8"]),
    ("Show the caption for the side view of the tray catch.", ["F9"]),
    ("How deep is a size two tray?", ["T6"]),
    ("How many sheets did batch one count?", ["T7"]),
    ("Which plant has the shortest average proof cycle?", ["T8"]),
    ("Which tray reached above 30 degrees Celsius at midday?", ["T9"]),
    ("How small can marks be before a proof cycle skips them?", ["print rule"]),
    ("Is the tray rim the same as the tray catch?", ["tray rim", "tray catch"]),
    ("Which definition covers the rapid proof cycle?", ["proof cycle rapid"]),
    ("Look up old slip.", ["old slip"]),
    ("What does the term old slip mean?", ["old slip"]),
]
CLARIFY = [
    ("Which proof cycle definition applies here?", ["proof cycle", "proof cycle rapid"]),
    ("Which slip term applies?", ["press slip", "return slip"]),
]
NEGATIVE = [
    "What is the average porosity of a tray?",
    "What is the average reflectivity of the tray rim?",
    "What is the tray's average density?",
    "What does Figure F8 mean?",
    "Tell me what the tray illustration means.",
    "How deep is a size three tray?",
    "How deep is a size six tray in T6?",
    "How many sheets did batch five count?",
    "How many sheets did batch five count in T7?",
    "How many days did batch two count?",
    "What is the proof cycle duration at the west plant?",
    "What is the average humidity in T9?",
    "What color is the tray rim in Figure F8?",
    "Which drawing shows the missing tray wheel?",
    "Show the caption for the overhead view of the tray wheel.",
    "Show the caption for Figure F8 in the ledger.",
    "Is the tray catch the same as a missing spring?",
    "Which definition covers the frozen proof cycle?",
    "What does the term airplane mean?",
    "What is the salinity of the tray catch?",
    "How heavy is the tray rim?",
    "How many loose sheets were counted in the press slip?",
    "Explain what the side view of the tray catch means.",
]


def score(ranker):
    summary = {}
    for mode, cases in (("support", SUPPORTED), ("ambiguous", CLARIFY),
                        ("abstain", [(q, []) for q in NEGATIVE])):
        failures = []
        for n, (question, expected) in enumerate(cases, 1):
            status, raw = nlp.select(question, INVENTORY, ranker)
            if mode == "support":
                ok = status in ("sources", "candidates") and [key for key, _ in raw] == expected
            elif mode == "ambiguous":
                ok = status == "ambiguous" and sorted(raw) == sorted(expected)
            else:
                ok = (status, raw) == nlp.EMPTY
            if not ok:
                failures.append((n, status))
        summary[mode] = (len(cases) - len(failures), len(cases), failures)
    return summary


class ContextPolicy(unittest.TestCase):
    def test_requests_and_near_misses(self):
        for mode, (got, total, failures) in score(None).items():
            with self.subTest(mode=mode):
                self.assertEqual(got, total, failures)

    def test_wrong_context_stays_closed_at_high_similarity(self):
        for question in NEGATIVE:
            with self.subTest(question=question):
                self.assertEqual(nlp.select(question, INVENTORY,
                                            lambda q, rows: [1.] + [0.] * (len(rows) - 1)), nlp.EMPTY)

    def test_no_scope_leak_across_documents(self):
        for q in ("Show the caption for the tray rim from the ledger.",
                  "Which definition in the atlas covers the rapid proof cycle?",
                  "Which slip term in the atlas applies?", "Find figure F8 from ledger."):
            self.assertEqual(nlp.select(q, INVENTORY, None), nlp.EMPTY, q)

    def test_exact_identity_and_candidate_marking(self):
        for query in ("Find T6", "show tray", "Look up tray rim", "Find F8"):
            self.assertEqual(nlp.select(query, INVENTORY, None)[0], "sources")
        self.assertEqual(nlp.select("What secures the sliding lid on the tray?",
                                    INVENTORY, None)[0], "candidates")

    def test_field_is_not_just_a_unit_or_an_id(self):
        data = [
            record("cart", "cart: a red cart with width 6 cm."),
            record("K2", "Table K2: Batch dimensions.", "Red cart width unavailable.",
                   "Blue cart depth 4 cm.", "Blue cart height 7 cm.", kind="table"),
            record("V3", "Figure V3: Steel cart.", kind="figure"),
            record("V4", "Figure V4: Steel cart with cracked wheels.", kind="figure"),
        ]
        for q in ("How deep is the red cart?", "What is the depth of the red cart in K2?",
                  "What color is V3?", "What is the finish of V3?",
                  "Show the caption for cracked wheels on V3.", "What is the average density of K2?",
                  "What material is the wheel on Figure V3 made from?",
                  "How deep is the green cart in K2?", "How wide is the blue cart in K2?",
                  "Which unknown part is hidden on V3?", "What is the volatility of the cart?"):
            with self.subTest(q=q):
                self.assertEqual(nlp.select(q, data, None), nlp.EMPTY)
        for q, key in (("How deep is the blue cart in K2?", "K2"),
                       ("How wide is the red cart?", "cart"),
                       ("Show the caption for cracked wheels on V4.", "V4"),
                       ("Find the caption for Figure V3", "V3")):
            with self.subTest(q=q):
                self.assertEqual([k for k, _ in nlp.select(q, data, None)[1]], [key])

    def test_two_named_subjects_on_one_row(self):
        data = [record("box", "box: a storage container."),
                record("felt pad", "felt pad: a cushion inside a box."),
                record("X3", "Table X3: Cushion temperature by box.", "Box one held a felt pad at 28 degrees Celsius.",
                       "Box two held a steel plate at 22 degrees Celsius.", kind="table")]
        for table in (None, "X3"):
            suffix = "" if table is None else " in " + table
            q = "Which box held a felt pad above 20 degrees Celsius" + suffix + "?"
            self.assertEqual([k for k, _ in nlp.select(q, data, None)[1]], ["X3"])
            q = "Did box two hold a felt pad above 20 degrees Celsius" + suffix + "?"
            self.assertEqual(nlp.select(q, data, None), nlp.EMPTY)

    def test_every_quantity_form_stays_within_named_row(self):
        data = [record("T9", "Table T9: Stores.", "Bay one reported 6 fans in 3 trays.",
                       "Bay two reported 1 battery in 5 trays.", kind="table")]
        for template in ("How many fans in bay {} in T9?", "How many fans are listed for bay {} in T9?",
                         "How many fans did bay {} report in T9?"):
            self.assertEqual(nlp.select(template.format("two"), data, None), nlp.EMPTY)
            self.assertEqual(nlp.select(template.format("one"), data, None)[1][0][0], "T9")
