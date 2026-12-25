"""R71. Independent public craft-fair probes."""
from unittest import TestCase

from neat import nlp
from tools.grounded import policy


def asset(key, kind, text, document="guide"):
    role = "caption" if kind == "table" else "passage"
    return dict(key=key, kind=kind, document=document,
                parts=[dict(id=key, page=1, quote=text, role=role)])


TIME = [
    asset("slot-a", "text", "Weaving in the hall starts at noon."),
    asset("slot-b", "text", "Weaving in hall starts at dusk.", "manual"),
]
PURPOSE = [
    asset("kit-a", "definition", "thread case: A container for storing spools."),
    asset("kit-b", "definition", "cabinet: A container for storing spools indoors.", "manual"),
]
TERMS = [
    asset("baton", "definition", "baton: A stick for mixing dyes."),
    asset("folio-b", "definition", "baton: A short rod for winding yarn.", "manual"),
]
TABLE = [asset("tally", "table", "Table tally: Booth fees by day.")]
WHEN = "When does weaving in the hall start?"
WHAT = "What do you call a container used to store spools?"
# Each choice is independently expected. Only the named assets are nominated.
CASES = (
    (TIME[:1], WHEN, ("slot-a",), "sources", ("slot-a",)),
    (TIME, WHEN, ("slot-a",), "abstained", ()),
    (TIME, WHEN, ("slot-b", "slot-a"), "abstained", ()),
    (PURPOSE[:1], WHAT, ("kit-a",), "sources", ("kit-a",)),
    (PURPOSE, WHAT, ("kit-a",), "abstained", ()),
    (TERMS, "What is baton?", ("baton", "folio-b"), "ambiguous", ("baton", "folio-b")),
    (TERMS, "What is baton?", ("baton",), "abstained", ()),
    (TERMS, "How does the manual define baton?", ("baton", "folio-b"), "sources", ("folio-b",)),
    (TABLE, "Show the entry in tally.", ("tally",), "abstained", ()),
    (TABLE, "Open the table tally.", ("tally",), "sources", ("tally",)),
    (TABLE, "Find the product of 12 and 4.", (), "blocked", ()),
    (TABLE, "Find the number of looms in the illustration.", (), "blocked", ()),
)


class Invariants(TestCase):
    def test_competition_and_preflight(self):
        for assets, q, ranked, expected, keys in CASES:
            with self.subTest(q=q, nominees=ranked):
                admitted = policy.permitted(q, inventory=nlp.Inventory(assets))
                if expected == "blocked":
                    self.assertFalse(admitted)
                    continue
                status, picks = policy.select(q, assets, list(ranked))
                found = tuple(p if isinstance(p, str) else p.key for p in picks)
                self.assertEqual((status, found), (expected, keys))

    def test_document_qualified_navigation(self):
        for q in ("Find baton in the guide", "Show baton from the guide"):
            with self.subTest(q=q):
                status, picks = policy.select(q, TERMS, ["baton", "folio-b"])
                self.assertEqual((status, [p.key for p in picks]), ("sources", ["baton"]))

    def test_aggregate_lookup(self):
        for operation in ("mean", "average"):
            with self.subTest(operation=operation):
                self.assertFalse(policy.permitted(f"Find the {operation} of 2 and 3"))

    def test_internal_key_colliding_with_other_printed_headings(self):
        unrelated = asset("baton", "definition", "rod: A stick held in one hand.")
        printed = [dict(TERMS[0], key="folio-a"), TERMS[1]]
        for rivals in (printed[:1], printed):
            with self.subTest(count=len(rivals)):
                data = [unrelated, *rivals]
                ranked = [a["key"] for a in data]
                self.assertEqual(policy.select("What is baton?", data, ranked), nlp.EMPTY)

    def test_symbolic_percentage_and_aggregate_before_lookup(self):
        for q in ("Find 20% of 80", "Find the total seats visible in Figure X1"):
            with self.subTest(q=q):
                self.assertFalse(policy.permitted(q, inventory=nlp.Inventory(TABLE)))
