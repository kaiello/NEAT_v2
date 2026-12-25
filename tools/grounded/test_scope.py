"""R13/R46/R71. Printed scope must be checked independently of the shortlist."""
from unittest import TestCase

from .scope import witnesses


def _asset(name, key, kind, line):
    return dict(id=name, document="book", key=key, kind=kind,
                parts=[dict(id=name + "-part", quote=line,
                            role="passage" if kind in ("text", "definition") else "caption")])


class Scope(TestCase):
    def ids(self, text, assets):
        found = witnesses(text, assets)
        self.assertEqual({p.key for p in found}, {p.key for p in witnesses(text, assets[::-1])})
        for p in found:
            self.assertEqual(p.support, (p.key + "-part",))
        return {p.key for p in found}

    def test_repeated_key_and_distinct_hidden_label(self):
        pages = [_asset("old", "D2", "figure", "Figure D2: Path."),
                 _asset("new", "D2", "figure", "Figure D2: Plan."),
                 _asset("other", "map", "figure", "Fig. D2: Ticket.")]
        self.assertEqual(self.ids("Open figure D2", pages), {"old", "new", "other"})
        pages.append(_asset("fourth", "plan", "figure", "Figure D2: View."))
        self.assertFalse(self.ids("Open figure D2", pages))

    def test_kind_and_internal_name_do_not_change_an_id(self):
        pages = [_asset("left", "D2", "table", "Table D3: Fees."),
                 _asset("right", "fees", "table", "Table D2: Opening times.")]
        self.assertFalse(self.ids("Show table D2", pages))
        self.assertEqual(self.ids("Show table D3", pages), {"left"})
        pages = [pages[1], _asset("other", "map", "figure", "Figure D2: Plan.")]
        self.assertFalse(self.ids("Show D2", pages))
        self.assertEqual(self.ids("Show table D2", pages), {"right"})

    def test_alternate_headings_and_descriptions(self):
        a = _asset("a", "box", "definition", "folder: A case for carrying sheets.")
        b = _asset("b", "bag", "definition", "folder: A cover.")
        self.assertEqual(self.ids("What is folder?", [a, b]), {"a", "b"})
        text = "What do they call a case used to carry sheets?"
        self.assertEqual(self.ids(text, [a]), {"a"})
        self.assertFalse(self.ids(text, [a, b]))
        rival = _asset("c", "bag", "definition", "satchel: A case used to carry the sheets at night.")
        self.assertFalse(self.ids(text, [a, rival]))

    def test_veto_by_incomplete_passage_or_longer_caption(self):
        a = _asset("a", "trip", "text", "The van leaves at noon.")
        b = _asset("b", "trip", "text", "Van leaves after the driver arrives.")
        self.assertEqual(self.ids("When does the van leave?", [a]), {"a"})
        self.assertFalse(self.ids("When does the van leave?", [a, b]))
        a = _asset("c", "F3", "figure", "Figure F3: Dock map.")
        b = _asset("d", "F4", "figure", "Figure F4: Dock map for visitors.")
        self.assertEqual(self.ids("Show the figure of the dock map", [a]), {"c"})
        self.assertFalse(self.ids("Show the figure of the dock map", [a, b]))
