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

    def test_catalog_passages_have_no_reliable_heading_boundary(self):
        for line in ("Q6 - (See P3.)", "Q6 (See P3.)", "Q6 [Ｓｅｅ P3.]"):
            a = item("Q6", "text", line)
            for q in ("Show Q6", "Show passage Q6"):
                with self.subTest(line=line, q=q):
                    self.assertEqual(policy.select(q, [a], ["Q6"]), nlp.EMPTY)
        a = item("Q6", "text", "Q6 - (Seed packets.)")
        self.assertTrue(policy.select("Show Q6", [a], ["Q6"])[1][0].navigation)

    def test_internal_colon_is_not_a_second_caption_heading(self):
        q = "Find both captions for the square tile figure"
        a = item("A1", "figure", "Figure A1 - Winter: Square tile")
        a["parts"].append(dict(id="next", role="continuation", page=2, quote="Figure A1 (continued) - Frost"))
        for select in (selection.select, policy.select):
            with self.subTest(module=select.__module__):
                self.assertEqual(select(q, [a], ["A1"]), nlp.EMPTY)
        a["parts"][0]["quote"] = "Figure A1 - Square tile"
        self.assertEqual(policy.select(q, [a], ["A1"])[1][0].support, ("one-part", "next"))

    def test_untyped_rows_never_become_caption_witnesses(self):
        a = item("summer", "table", "Table T7 - Opening hours")
        a["parts"].append(dict(id="row", page=1, quote="Doors 2"))
        q = "Show table T7"
        self.assertEqual(scope.witnesses(q, [a])[0].support, ("one-part",))
        self.assertEqual(policy.select(q, [a], ["summer"])[1][0].support, ("one-part",))

    def test_native_line_addresses_are_indivisible(self):
        for key in ("page-3-line-6", "page-3-line-6-at-12"):
            a = item(key, "text", "The park opens at dawn.")
            with self.subTest(key=key):
                _, picks = policy.select("Open " + key, [a], [key])
                self.assertTrue(picks[0].navigation)
                for q in (key, "Show 3-6", "Show page 3 line 6", "Open " + key + " and 6"):
                    self.assertEqual(policy.select(q, [a], [key]), nlp.EMPTY)


class TypedPrefix(TestCase):
    def test_optional_prefix_preserves_exact_owner(self):
        for key in ("page-1-line-2", "page-41-line-32-at-17", "R5.2", "notes_7B", "text-Z8"):
            a = item(key, "text", "A garden gate.")
            for verb in ("Open", "Show", "Find", "Look up"):
                with self.subTest(key=key, verb=verb):
                    plain = f"{verb} {key}"
                    typed = f"{verb} text {key}"
                    expected = policy.select(plain, [a], [key])
                    self.assertTrue(expected[1][0].navigation)
                    self.assertEqual(policy.select(typed, [a], [key]), expected)
                    self.assertEqual(scope.witnesses(typed, [a]), scope.witnesses(plain, [a]))

    def test_no_fallback_for_a_missing_or_competing_literal(self):
        q = "Show text P3"
        a = item("P3", "text", "A garden gate.")
        b = item("text P3", "definition", "text P3: A banner.", "two")
        for assets in ([b], [b, a], [a, b]):
            self.assertEqual(policy.select(q, assets, [i["key"] for i in assets]), nlp.EMPTY)
        rival = item("other", "definition", "P3: Turnstiles.", "three")
        self.assertEqual(policy.select(q, [a, rival], ["P3"]), nlp.EMPTY)
        self.assertFalse(scope.witnesses(q, [a, rival]))
        self.assertEqual(policy.select(q, [a, item("p3", "text", "A pond.", "two")], ["P3", "p3"]), nlp.EMPTY)

    def test_exact_shortlist_budget_and_type(self):
        a = item("R5.2", "text", "Seed packets.")
        b = item("R5", "text", "Seed trays.", "two")
        q = "Open text R5.2"
        self.assertEqual(selection.select(q, [a], ["R5.2"]), nlp.EMPTY)
        self.assertEqual(policy.select(q, [a, b], ["R5"]), nlp.EMPTY)
        self.assertEqual(policy.select(q, [dict(a, parts=a["parts"] * 97)], ["R5.2"]), nlp.EMPTY)
        for line in ("R5.2 - (See R5.)", "Other labels (Ｓｅｅ R5)."):
            self.assertEqual(policy.select(q, [item("R5.2", "text", line)], ["R5.2"]), nlp.EMPTY)
        for bad in ("Show text R5.20", "Show figure R5.2", "Open text R5.2 and R5",
                    "Open text R5.2 value", "Open text text R5.2", "Open text R5.2 R5.2"):
            self.assertEqual(policy.select(bad, [a, b], ["R5.2", "R5"]), nlp.EMPTY, bad)
        for q in ("Open Q35-2", "Open text Q35-2", "Open text 35-2"):
            self.assertFalse(policy.permitted(q), q)


class LiteralCompetition(TestCase):
    def test_every_eligible_literal_vetoes_both_partitions(self):
        from itertools import product

        misses = []
        for key, verb, kind in product(("P3", "R5.2", "page-7-line-2-at-16"),
                                       ("open", "show", "find", "look up"),
                                       ("definition", "text", "table", "figure", "image")):
            owner = item(key, "text", "Seed packets.")
            command = f"{verb} text {key}"
            for question, literal in ((command, "text " + key), (command, command),
                                      (command.upper(), "text   " + key),
                                      (command.replace(" ", "  "), "text " + key),
                                      (command.replace(" ", "  ") + "?", "text " + key + "?"),
                                      (command + "?", "text " + key + "?"), (command + "?", command + "?")):
                rival = item(literal, kind, "Other catalog item.", "two")
                for assets in ([owner, rival], [rival, owner]):
                    status = policy.select(question, assets, [key])[0]
                    split = [dict(a, document=a["id"]) for a in assets]
                    if status != "abstained" or scope.witnesses(question, assets) or scope.witnesses(question, split):
                        misses.append((question, kind, literal))
        self.assertEqual(len(misses), 0, misses[:4])

    def test_full_command_is_a_literal_even_without_a_type(self):
        a = item("P3", "text", "Summer map.")
        b = item("Open P3", "text", "Winter map.", "two")
        self.assertFalse(scope.witnesses("Open P3", [a, b]))
        self.assertEqual(policy.select("Open P3", [a, b], ["P3", "Open P3"]), nlp.EMPTY)

    def test_distinct_addresses_still_need_their_own_witnesses(self):
        a = item("P3", "text", "Summer map.")
        b = item("P3", "text", "Winter map.", "two")
        c = item("text P30", "definition", "P30: Map rack.", "three")
        d = item("text P3", "text", "Visitor guide.", "four")
        for assets in ([a, b, c], [b, c, a]):
            picks = scope.witnesses("Open text P3", assets)
            self.assertEqual({p.key for p in picks if p.navigation}, {"one", "two"})
            self.assertFalse(scope.witnesses("Open text P3", assets + [d]))
        self.assertEqual(scope.witnesses("Show P3", [a, d]), scope.witnesses("Show P3", [a]))
        self.assertEqual(policy.select("Show text P3", [a, c], ["text P30"]), nlp.EMPTY)


class PoliteNavigation(TestCase):
    def test_whole_command_retains_nomination_and_navigation(self):
        for key in ("text-Z8", "R5.2", "page-7-line-2-at-16", "notes_7B", "please-K7"):
            a = item(key, "text", "Walk along the path.")
            other = item("Z8", "text", "Walk along the lake.", "two")
            for verb in ("Open", "Show", "Find", "Look up"):
                for prefix in ("", "text "):
                    command = f"{verb} {prefix}{key}"
                    expected = policy.select(command, [a, other], [key])
                    self.assertTrue(expected[1][0].navigation)
                    for q in ("Please " + command, "PLEASE,  " + command.upper(), command + " please",
                              command + ", please?", "Please " + command + " please?"):
                        with self.subTest(q=q):
                            self.assertEqual(policy.select(q, [a, other], [key]), expected)
                            self.assertEqual(scope.witnesses(q, [a, other]), scope.witnesses(command, [a, other]))
                            self.assertEqual(policy.select(q, [a, other], ["Z8"]), nlp.EMPTY)

    def test_original_and_exposed_literals_compete_globally(self):
        from itertools import product

        misses = []
        for key, kind in product(("P3", "text-Z8", "page-1-line-2"), ("text", "definition", "figure")):
            a = item(key, "text", "A garden gate.")
            for q, forms in (
                (f"Please   look up text {key}?", ("Please look up text K", "Look up text K", "text K", "K")),
                (f"Open text {key} please?", ("Open text K please", "text K please", "K please",
                                              "Open text K", "text K", "K")),
                (f"Find {key}, please?", ("Find K, please", "K, please", "Find K", "K")),
            ):
                for form, punctuation in product(forms, ("", "?")):
                    literal = form.replace("K", key) + punctuation
                    if literal == key:
                        continue
                    b = item(literal, kind, "A different item.", "two")
                    for group in ([a, b], [b, a]):
                        split = [dict(x, document=x["id"]) for x in group]
                        if (policy.select(q, group, [key]) != nlp.EMPTY or scope.witnesses(q, group)
                                or scope.witnesses(q, split)):
                            misses.append((q, literal, kind))
        self.assertEqual(len(misses), 0, misses[:4])

    def test_no_new_detail_type_arithmetic_or_pointer_path(self):
        a = item("text-Z8", "text", "A garden gate.")
        for q in ("Open please text-Z8", "Please open Z8", "Please show figure text-Z8",
                  "Open text-Z8 value please", "Please open text-Z8 and Z8", "Open text-Z8 please now"):
            self.assertEqual(policy.select(q, [a], [a["key"]]), nlp.EMPTY, q)
            self.assertFalse(scope.witnesses(q, [a]), q)
        for q in ("Please open text Q35-2", "Show Q35-2 please", "Please open page-1-line-2 plus 7"):
            self.assertFalse(policy.permitted(q), q)
        a["parts"][0]["quote"] = "Route (See K2.)"
        for q in ("Please open text-Z8", "Open text text-Z8 please"):
            self.assertEqual(policy.select(q, [a], [a["key"]]), nlp.EMPTY, q)

    def test_cannot_strip_a_second_layer_or_rewrite_a_pin(self):
        from . import collection

        a = item("P3", "text", "A garden gate.")
        for q in ("Open P3 please please", "Open P3 please for me"):
            self.assertEqual(policy.select(q, [a], ["P3"]), nlp.EMPTY, q)
            self.assertFalse(scope.witnesses(q, [a]), q)
        pin = ("trail", "r1", "v1")
        self.assertEqual(collection._parse("Open P3 in trail r1 v1, please?"), ("Open P3, please", pin, False, True))
        self.assertEqual(collection._parse("Open P3 in trail r1 please"),
                         ("Open P3", ("trail", "r1", "please"), False, False))
        for q in ("Open P3 in trail, please", "Open figure P3 in trail r1 v1 please",
                  "Open P3 in trail r1 v1 please please"):
            self.assertIsNone(collection._parse(q), q)

    def test_politeness_does_not_extend_punctuation(self):
        a = item("text-Z8", "text", "A garden gate.")
        for q in ("Please open text-Z8!", "Please open text-Z8??", "Open text-Z8 please."):
            self.assertEqual(policy.select(q, [a], ["text-Z8"]), nlp.EMPTY)

    def test_polite_literal_can_veto_a_printed_fallback(self):
        for kind, quote in (("definition", "H7: A map."), ("figure", "Figure H7: A map."),
                            ("table", "Table H7 - Routes")):
            a = item("H7", kind, quote)
            for q, literal in (("Please open H7", "Please open H7"), ("Show H7 please", "H7 please")):
                with self.subTest(kind=kind, q=q):
                    b = item(literal, "text", "A different item.", "two")
                    self.assertEqual(policy.select(q, [a], ["H7"])[0], "sources")
                    self.assertEqual(policy.select(q, [a, b], ["H7"]), nlp.EMPTY)
                    self.assertFalse(scope.witnesses(q, [dict(a, document="hill"), dict(b, document="bay")]))

    def test_all_preserved_forms_compete_by_heading_independently_of_alias(self):
        cases = (("Please open E5", "Please open E5", "E5", "definition"),
                 ("Show E6 please", "E6 please", "E6", "definition"),
                 ("Please open text E7", "text E7", "E7", "text"),
                 ("Open text E7", "text E7", "E7", "text"),
                 ("Please look up text R5.2?", "Look up text R5.2?", "R5.2", "text"),
                 ("Please look up text R5.2?", "R5.2?", "R5.2", "text"),
                 ("Please, find E8, please?", "E8, please?", "E8", "figure"),
                 ("Open T9 please", "Open T9 please", "T9", "table"))
        for q, heading, key, kind in cases:
            line = {"definition": key + ": A gate.", "text": "A garden.",
                    "figure": "Figure E8: A bridge.", "table": "Table T9 - Fares"}[kind]
            a = item(key, kind, line)
            self.assertTrue(policy.select(q, [a], [key])[1], q)
            for alias in ("sign", heading):
                for sep in (": ", ". ", " – ", " — "):
                    with self.subTest(q=q, heading=heading, alias=alias, sep=sep):
                        line = heading.upper().replace(" ", "  ") + sep + "A sign."
                        b = item(alias, "definition", line, "two")
                        for assets in ([a, b], [b, a]):
                            self.assertFalse(policy.permitted(q, inventory=nlp.Inventory(assets)))
                            self.assertEqual(policy.select(q, assets, [key]), nlp.EMPTY)
                            self.assertEqual(selection.select(q, assets, [key], text_navigation=True), nlp.EMPTY)
                            self.assertFalse(scope.witnesses(q, assets))
                            self.assertFalse(scope.witnesses(q, [dict(x, document=x["id"]) for x in assets]))

    def test_body_words_and_titles_never_supply_competing_headings(self):
        q = "Please open text E7"
        a = item("E7", "text", "A footpath.")
        for kind, line in (("text", "text E7: A display."), ("definition", "S6: text E7"),
                           ("figure", "Figure F2: text E7"), ("table", "Table T5 - text E7"),
                           ("definition", "text E7 extension: A display.")):
            with self.subTest(kind=kind, line=line):
                assets = [a, item("sign", kind, line, "two")]
                self.assertTrue(policy.permitted(q, inventory=nlp.Inventory(assets)))
                self.assertTrue(policy.select(q, assets, ["E7"])[1][0].navigation)
                self.assertTrue(scope.witnesses(q, assets)[0].navigation)


class PunctuatedAddress(TestCase):
    def test_terminal_mark_competes_after_removing_type_and_politeness(self):
        from itertools import product

        for key, verb, prefix in product(("R5.2", "P5", "page-1-line-2", "text-Z8"),
                                         ("Open", "Show", "Find", "Look up"), ("", "text ")):
            a = item(key, "text", "A map.")
            cmd = f"{verb} {prefix}{key}"
            rivals = (item(key + "?", "text", "A ferry.", "two"),
                      item("notice", "definition", key + "?: A sign.", "two"),
                      item(key + "?", "definition", key + "?: A sign.", "two"))
            for q, b in product((cmd, "Please " + cmd, cmd + ", please", "Please, " + cmd + " please"), rivals):
                with self.subTest(q=q, alias=b["key"], kind=b["kind"]):
                    assets = [a, b]
                    split = [dict(x, document=x["id"]) for x in assets[::-1]]
                    self.assertFalse(policy.permitted(q + "?", inventory=nlp.Inventory(assets)))
                    self.assertEqual(policy.select(q + "?", assets, [key]), nlp.EMPTY)
                    self.assertEqual(selection.select(q + "?", assets, [key], text_navigation=True), nlp.EMPTY)
                    self.assertFalse(scope.witnesses(q + "?", assets))
                    self.assertFalse(scope.witnesses(q + "?", split))
                    # No punctuation in the request, or no eligible rival.
                    for request, inventory in ((q, assets), (q + "?", [a])):
                        pick, = policy.select(request, inventory, [key])[1]
                        self.assertTrue(pick.navigation and pick.key == key)
                        proof, = scope.witnesses(request, inventory)
                        self.assertTrue(proof.navigation and proof.key == a["id"])

    def test_veto_preserves_only_complete_supplied_forms(self):
        a = item("R5.2", "text", "Timetable.")
        for q in ("Look up R5.2?", "Look up text R5.2?", "Please look up text R5.2?"):
            for literal in ("R5?", "5.2?", "R5.2!", "R5.2??", "R5.2? extension", "R5.2.1?"):
                b = item("notice", "definition", literal + ": A sign.", "two")
                self.assertTrue(policy.select(q, [a, b], [a["key"]])[1][0].navigation)
                self.assertTrue(scope.witnesses(q, [a, b])[0].navigation)
        b = item("notice", "definition", "text R5.2?: A sign.", "two")
        self.assertTrue(scope.witnesses("Look up R5.2?", [a, b])[0].navigation)
        self.assertFalse(scope.witnesses("Look up text R5.2?", [a, b]))
