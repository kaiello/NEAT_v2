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


class MeasuredEvidence(unittest.TestCase):
    def test_no_unprinted_table_subject(self):
        for q in ("What is the temperature of the copper tray at midday?",
                  "What is the proof cycle duration at the central plant?",
                  "What is the proof cycle duration at the harbor plant?",
                  "What is the temperature of the copper tray in T9?",
                  "What is the highest temperature of a copper tray in T9?"):
            for ranker in (None, lambda _, rows: [1.] * len(rows)):
                with self.subTest(question=q):
                    self.assertEqual(nlp.select(q, INVENTORY, ranker), nlp.EMPTY)

    def test_unit_and_qualifiers_must_share_a_row(self):
        for field, value in (("pressure", "8 psi"), ("voltage", "7 volts"), ("current", "2 A"),
                             ("weight", "7 kg"), ("wattage", "8 watts"), ("torque", "4 N.m")):
            data = [record("R4", f"Table R4: Pump {field}.", f"Green pump {value}.",
                           "Amber pump 5 seconds.", kind="table")]
            for suffix in ("", " in R4"):
                for color in ("amber", "red", "green"):
                    q = f"What is the {field} of the {color} pump{suffix}?"
                    with self.subTest(q=q):
                        status, hits = nlp.select(q, data, None)
                        if color == "green":
                            self.assertIn(status, ("sources", "candidates"))
                            self.assertEqual([k for k, _ in hits], ["R4"])
                        else:
                            self.assertEqual((status, hits), nlp.EMPTY)

    def test_definition_scope(self):
        for q in ("What does the term tray mean in the ledger?",
                  "In the ledger, what does the term tray mean?"):
            self.assertEqual(nlp.select(q, INVENTORY, None), ("sources", [("tray", "reference")]))
            self.assertEqual(nlp.select(q.replace("ledger", "atlas"), INVENTORY, None), nlp.EMPTY)

    def test_qualitative_superlative_needs_all_concepts(self):
        data = [record("ridge line", "ridge line: the crest marking the highest point of the roof.")]
        status, hits = nlp.select("What marks the highest point of the roof?", data, None)
        self.assertEqual((status, [k for k, _ in hits]), ("candidates", ["ridge line"]))
        for q in ("What is the highest density of the roof?", "What marks the lowest point of the roof?",
                  "What marks the highest point of the roof beam?"):
            self.assertEqual(nlp.select(q, data, None), nlp.EMPTY)

    def test_measurement_cannot_supply_the_requested_row_number(self):
        table = [record("R4", "Table R4: Voltage and pressure by chamber.",
                        "Chamber 4: 8 V.", "Chamber 8: 4 psi.", kind="table")]
        for q in ("What is the voltage of chamber 8 in R4?", "What is the pressure of chamber 4?",
                  "How many volts for chamber 8 in R4?"):
            self.assertEqual(nlp.select(q, table, None), nlp.EMPTY)
        q = "How many volts for chamber 4 in R4?"
        self.assertEqual([k for k, _ in nlp.select(q, table, None)[1]], ["R4"])

    def test_explicit_units_and_numbered_qualifiers(self):
        table = [record("R4", "Table R4: Voltage and pressure by chamber.",
                        "Chamber 4: 5 V.", "Chamber 8: 8 psi.", kind="table")]
        for q in ("What is the voltage of chamber 8?", "How many volts for chamber 8 in R4?",
                  "What is the pressure of chamber 4 in R4?"):
            self.assertEqual(nlp.select(q, table, None), nlp.EMPTY)
        for q in ("What is the voltage of chamber 4?", "What is the pressure of chamber 8 in R4?"):
            self.assertEqual([k for k, _ in nlp.select(q, table, None)[1]], ["R4"])


class RowLanguage(unittest.TestCase):
    """R42-R44. Spelling and framing may change, the required evidence may not."""

    def check(self, inventory, question, expected=None):
        for ranker in (None, lambda _, rows: [1.] * len(rows)):
            with self.subTest(question=question, ranked=ranker is not None):
                answer = nlp.select(question, inventory, ranker)
                if expected is None:
                    self.assertEqual(answer, nlp.EMPTY)
                else:
                    self.assertIn(answer[0], ("sources", "candidates"))
                    self.assertEqual([key for key, _ in answer[1]], [expected])

    def test_numbered_subject_and_compatible_unit_on_same_row(self):
        for heading in ("Electrical ratings", "Voltage and pressure by chamber"):
            table = [record("R4", f"Table R4: {heading}.", "Chamber 4: 5 V.",
                            "Chamber 8: 8 psi.", kind="table")]
            for ending in ("", " in volts", " in volts in R4"):
                self.check(table, f"What is the voltage of chamber 4{ending}?", "R4")
                self.check(table, f"What is the voltage of chamber 8{ending}?")
            self.check(table, "What is the voltage of chamber 4 in milliamps?")
            self.check(table, "What is the pressure of chamber 4 in R4?")

    def test_dimension_aliases_and_articles(self):
        for header, value, prop in (("Pump current", "2 A", "amperage"),
                                    ("Pump weight", "7 kg", "mass")):
            table = [record("R4", f"Table R4: {header}.", f"Green pump {value}.",
                            "White pump inspected 2 a day.", kind="table")]
            self.check(table, f"What is the {prop} of the green pump?", "R4")
            self.check(table, f"What is the {prop} of the white pump in R4?")
        table = [record("R5", "Table R5: Electrical ratings.", "Green pump: 250 mA.",
                        "Gray pump: 9 V.", kind="table")]
        self.check(table, "What is the current of the green pump in milliamps?", "R5")
        self.check(table, "What is the current of the gray pump in milliamps in R5?")
        self.check(table, "What is the voltage of the green pump in R5?")
        self.check(table, "What is the current of the green pump in a cellar in R5?")

    def test_direct_measurement_needs_the_requested_dimension(self):
        table = [record("R7", "Table R7: Electrical ratings.", "Sensor 5 A.", kind="table")]
        self.check(table, "What is the amperage of R7?", "R7")
        self.check(table, "What is the torque of R7?")
        self.check(table, "What is the wattage of R7?")
        self.check(table, "What is the mass of R7?")

    def test_same_unit_does_not_prove_an_axis_or_temperature(self):
        for axis in ("length", "dimensions", "width"):
            table = [record("K2", f"Table K2: Shelf {axis}.", "Oak shelf 30 cm.", kind="table")]
            self.check(table, "What is the length of the oak shelf in centimeters?",
                       "K2" if axis == "length" else None)
            self.check(table, "What is the depth of the oak shelf in centimeters in K2?")
        table = [record("K2", "Table K2: Tray angles.", "Gray tray 30 degrees.", kind="table")]
        self.check(table, "What is the temperature of the gray tray in K2?")

        table = [record("K2", "Table K2: Tray readings.", "Gray tray 30 degrees Fahrenheit.",
                        "Blue tray 20 degrees Celsius.", kind="table")]
        self.check(table, "What is the temperature of the gray tray in Celsius in K2?")
        self.check(table, "What is the temperature of the blue tray in Celsius in K2?", "K2")

    def test_framing_and_row_inflections(self):
        table = [record("P8", "Table P8: Seal kit.", "Retainer rings 4",
                        "Wave springs 6", kind="table")]
        self.check(table, "How many retainer rings are in P8 in total?", "P8")
        self.check(table, "How many gaskets are in P8 in total?")
        self.check(table, "How many wave rings are in P8 in total?")
        self.check(INVENTORY, "Which tray can reach above 30 degrees Celsius at midday?", "T9")
        self.check(INVENTORY, "What temperature is listed for the clay tray at midday?", "T9")
        self.check(INVENTORY, "What temperature is listed for the copper tray at midday?")
        self.check(INVENTORY, "Which plant shows the shortest average proof cycle?", "T8")

    def test_time_units_and_counted_objects_are_not_interchangeable(self):
        rows = [record("M9", "Table M9: Batch checks.", "Bay one reported 6 fans in 3 trays.",
                       "Bay two reported 1 fan in 4 seconds.", kind="table")]
        self.check(rows, "How many trays did bay one report in M9?")
        self.check(rows, "What is the value for bay one in seconds in M9?")
        self.check(rows, "What is listed for bay one in seconds in M9?")
        self.check(rows, "How many seconds for bay two in M9?", "M9")

    def test_mid_clause_definition_scope(self):
        self.check(INVENTORY, "What does the term tray in the ledger mean?", "tray")
        for doc in ("atlas", "unknown"):
            self.check(INVENTORY, f"What does the term tray in the {doc} mean?")
