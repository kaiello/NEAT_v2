"""R07/R15/R46. Controlled shortlist omissions on the synthetic collection."""
from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from tools.grounded import collection
from . import collection_search, test_collection_search


class GroundedSearch(TestCase):
    @classmethod
    def setUpClass(cls):
        # Share only the established synthetic setup and observing rank double.
        example = test_collection_search.Collection
        cls.addClassCleanup(example.doClassCleanups)
        example.setUpClass()

    def setUp(self):
        self.case = case = test_collection_search.Collection()
        self.addCleanup(case.doCleanups)
        case.setUp()
        self.counts = Counter()
        self.api = collection.enable(case.reader, counts=self.counts)
        self.first = "What is L1 in atlas r1 printing-1?"

    def test_declines_whole_request_before_member_reads(self):
        with patch.object(collection_search._Member, "snapshot") as opened:
            for text in ("Explain figure G3", "Find the difference between nine and six",
                         "How many seats are listed in table L1?", "Show the cell of L1",
                         "Show G3 and calculate the rate", "What is L1 in atlas?",
                         "What is L1 in atlas r1 printing-1.?", "What is L1 in atlas r2 printing-1?",
                         "Show G3 and show G2", "What does G2 refer to in the diagram?", "X"*241, {}):
                with self.subTest(text=text):
                    self.assertEqual(self.api.ask(text), dict(status="abstained"))
            opened.assert_not_called()
        self.assertFalse(self.case.calls)

    def test_member_abstention_cannot_promote_a_rival(self):
        self.case.rank.side_effect = lambda engine, *a, **kw: (
            [] if engine.head["edition"] == "r2" else self.case.nominate(engine, *a, **kw))
        self.assertEqual(self.api.ask("What is L1?"), dict(status="abstained"))
        self.assertGreater(self.counts["no_nominees"], 0)
        self.assertEqual(self.api.ask(self.first)["evidence"][0]["quote"], "L1: Blue strip.")

    def test_no_nominees_no_options_and_no_answers(self):
        self.case.rank.side_effect = lambda *args, **kw: []
        for text in (self.first, "What is L1?", "What does G2 refer to?"):
            self.assertEqual(self.api.ask(text), dict(status="abstained"))

    def test_both_grants_before_binding_and_no_hidden_sibling_promotion(self):
        self.case.actor = "partial"
        for text in ("What is L1?", "What is L1 in atlas r2 printing-2?", "What does G2 refer to?"):
            self.assertEqual(self.api.ask(text), dict(status="withheld"))
        self.assertNotIn("r2", self.case.calls)
        self.case.calls.clear()
        self.assertEqual(self.api.ask(self.first)["evidence"][0]["edition"], "r1")
        self.assertEqual(self.case.calls, ["r1"])

    def test_change_during_nomination_stops_remaining_work(self):
        def switch(*args, **kw):
            keys = self.case.nominate(*args, **kw)
            self.case.actor = "limited"
            return keys

        self.case.rank.side_effect = switch
        self.assertEqual(self.api.ask("What is L1?"), dict(status="withheld"))
        self.assertEqual(len(self.case.calls), 1)

    def test_default_and_qualified_options(self):
        text = "Show G3 and show G2"
        self.assertEqual(self.api.ask(text), dict(status="abstained"))
        self.assertEqual(self.case.reader.ask(text)["status"], "sources")
        self.assertEqual(self.api.ask("What is L1?"), self.case.reader.ask("What is L1?"))
        self.assertEqual(self.api.ask(self.first), self.case.reader.ask(self.first))
        self.assertGreater(self.counts["nominations"], 0)
        self.assertTrue(all(type(n) is int for n in self.counts.values()))

    def test_last_catalog_must_be_pinned_before_first_nomination(self):
        last = next(e for e in self.case.live.engines.values() if e.head["edition"] == "r3")
        with patch.object(last.inventory, "assets", []):
            self.assertEqual(self.api.ask("What is L1?"), dict(status="withheld"))
        self.assertFalse(self.case.calls)

    def test_initial_subject_still_owns_search_after_nested_delivery(self):
        search = collection.edition_reader.Reader.search
        def changed(reader, request):
            answer = search(reader, request)
            self.case.actor = "atlas"  # Another reader who can also open the first original.
            return answer

        with patch.object(collection.edition_reader.Reader, "search", changed):
            self.assertEqual(self.api.ask(self.first), dict(status="withheld"))
        self.assertEqual(self.case.actor, "atlas")

    def test_a_printed_pointer_is_never_a_standalone_answer(self):
        self.assertEqual(self.api.ask("Show G2"), dict(status="abstained"))
        self.case.actor = "partial"
        self.assertEqual(self.api.ask("What is G2?"), dict(status="withheld"))
        self.assertEqual(self.api.ask("What does G2 refer to in guide r3 printing-3?"), dict(status="withheld"))
        self.assertNotIn("r2", self.case.calls)

    def test_general_request_screen_precedes_member_fanout(self):
        with patch.object(collection, "_eligible", wraps=collection._eligible) as available:
            for q in ("Explain figure L1", "Show the entry in table L1", "Calculate loan terms",
                      "Find the product of six times five"):
                self.assertEqual(self.api.ask(q), dict(status="abstained"))
            available.assert_not_called()
        self.assertFalse(self.case.calls)

    def test_link_destination_must_agree_with_printed_identity(self):
        from dataclasses import replace
        _, check, _, plan = self.api._begin()
        origin, = plan.links
        target = plan.links[origin]
        mid, asset = plan.assets[target]
        member = plan.members[mid]
        self.assertEqual(collection._destination(plan, check, origin).key, asset["id"])
        for rival in (dict(asset, parts=[dict(asset["parts"][0], quote="L2: Orange strip.")]),
                      dict(asset, key="other", id="other")):
            assets = [rival] if rival["id"] == asset["id"] else [asset, rival]
            changed = replace(member, index=dict(member.index, assets=assets))
            view = replace(plan, members={**plan.members, mid: changed})
            self.assertIsNone(collection._destination(view, check, origin))

    def test_direct_and_linked_endpoints_use_the_same_printed_heading(self):
        from dataclasses import replace
        _, check, _, plan = self.api._begin()
        origin, = plan.links
        target = plan.links[origin]
        mid, asset = plan.assets[target]
        member = plan.members[mid]

        def view(line):
            entry = dict(asset, parts=[dict(asset["parts"][0], quote=line)])
            changed = replace(member, index=dict(member.index, assets=[entry]))
            return replace(plan, members={**plan.members, mid: changed},
                           assets={**plan.assets, target: (mid, entry)})

        for separator in (": ", ". ", " – ", " — "):
            with self.subTest(separator=separator):
                prefix = target.key + separator
                for body in ("See A9 in guide r3 printing-3.", "  sEe  B3.", "See also C2."):
                    current = view(prefix + body)
                    self.assertFalse(collection._standalone(current, check, [target]))
                    self.assertIsNone(collection._destination(current, check, origin))
                current = view(prefix + "Seed packets.")
                self.assertTrue(collection._standalone(current, check, [target]))
                self.assertEqual(collection._destination(current, check, origin).key, asset["id"])
        for line in ("Fig. F3: See B2.", "See Q4."):
            self.assertFalse(collection._standalone(view(line), check, [target]))

    def test_explicit_local_navigation_keeps_the_granted_origin_only(self):
        answer = self.case.reader.ask("Show G3 and show G2")
        self.assertEqual(answer["status"], "sources")
        self.assertEqual([(r["key"], r["role"]) for r in answer["evidence"]],
                         [("G3", "support"), ("G2", "navigation")])
        self.assertEqual(self.case.reader.ask("What is G2?"), dict(status="abstained"))
        self.case.actor = "partial"
        self.assertEqual(self.case.reader.ask("Show G3 and show G2"), dict(status="withheld"))

    def test_abbreviated_caption_cannot_mask_another_pointer(self):
        from dataclasses import replace
        _, check, _, plan = self.api._begin()
        origin, = plan.links
        target = plan.links[origin]
        mid, asset = plan.assets[target]
        member = plan.members[mid]
        for prefix in ("Fig. L1. ", "Fig. L1 — ", "Figure L1 ", "Figure L1:"):
            for title, accepted in (("See Q4 in guide r3 printing-3.", False), ("Seed samples.", True)):
                with self.subTest(prefix=prefix, title=title):
                    part = dict(asset["parts"][0], quote=prefix + title, role="caption")
                    entry = dict(asset, kind="figure", parts=[part])
                    changed = replace(member, index=dict(member.index, assets=[entry]))
                    view = replace(plan, members={**plan.members, mid: changed},
                                   assets={**plan.assets, target: (mid, entry)})
                    self.assertEqual(collection._standalone(view, check, [target]), accepted)
                    self.assertEqual(collection._destination(view, check, origin) is not None, accepted)
