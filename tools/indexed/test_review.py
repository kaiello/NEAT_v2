"""R71. Independent controls on fresh names and alternative object kinds."""
from copy import deepcopy
import unittest

from .selection import select
from .test_selection import asset


def plate(key, kind, pages):
    prefix = f"{kind.title()} {key}"
    captions = [prefix + ": Violet rotor."] + [prefix + " (continued): Spindle." for _ in pages[1:]]
    item = asset(key, *captions, kind=kind)
    for p, n in zip(item["parts"], pages, strict=True):
        p["page"] = n
    return item


class Review(unittest.TestCase):
    def test_source_and_destination_type_have_distinct_roles(self):
        for kind in ("image", "table", "figure"):
            dest = plate("K8", kind, (1,))
            start = dict(asset("dial note", "dial note: See K8.", kind="definition"),
                         see="K8", document="glossary")
            for q, expected in ((f"Which {kind} does dial note point to?", "sources"),
                                (f"Which {kind} does the definition dial note refer to?", "sources"),
                                (f"Which {kind} does the passage dial note point to?", "abstained"),
                                (f"Does the definition dial note point to a {kind}?", "sources"),
                                ("Does dial note point to a definition?", "abstained"),
                                ("Which definition does dial note point to?", "abstained"),
                                ("Where does the image dial note point?", "abstained"),
                                ("Which red figure does dial note point to?", "abstained")):
                with self.subTest(kind=kind, query=q):
                    self.assertEqual(select(q, [start, dest], ["dial note"])[0], expected)

    def test_all_pages_is_scoped_to_one_asset(self):
        item = plate("K8", "image", (2, 4, 7))
        other = plate("K9", "image", (3,))
        other["parts"][0]["quote"] = "Image K9: Yellow rotor."
        status, picks = select("Show all pages for the violet rotor photo", [item, other], ["K9", "K8"])
        self.assertEqual(status, "sources")
        self.assertEqual(picks[0].support, ("K8-0", "K8-1", "K8-2"))
        self.assertEqual(select("Open all pages of the violet rotor photo", [item], ["K8"])[1], picks)
        self.assertEqual(select("Open both pages of K8", [item], ["K8"]), ("abstained", []))
        self.assertEqual(select("Show all pages for the rotor photo", [item, other], ["K8"]),
                         ("abstained", []))

    def test_distinct_printed_continuation_required(self):
        for kind in ("image", "table", "figure"):
            original = plate("K8", kind, (2, 4))
            for query, ids in (("Open the continuation of K8", ("K8-1",)),
                               ("Open both printed captions of K8", ("K8-0", "K8-1")),
                               ("Find 2 original pages of K8", ("K8-0", "K8-1"))):
                with self.subTest(kind=kind, query=query):
                    status, picks = select(query, [original], ["K8"])
                    self.assertEqual(status, "sources")
                    self.assertEqual(picks[0].support, ids)
                    for change in (dict(page=2), dict(quote="Spindle 4"),
                                   dict(quote="Figure K9 (continued): Rotor.")):
                        bad = deepcopy(original)
                        bad["parts"][1].update(change)
                        self.assertEqual(select(query, [bad], ["K8"]), ("abstained", []))

    def test_plural_caption_and_modifiers(self):
        prose = asset("travel note", "Keep travel note dry.", kind="text")
        item = plate("P6", "figure", (1, 2))
        for q in ("Show captions of travel note", "Show the caption of travel note",
                  "Show the red continuation of P6", "Show the continuation of P6 on page 8",
                  "Show the continuation of figure P7", "Show both pages of P6 and P7"):
            self.assertEqual(select(q, [prose, item], ["travel note", "P6"]), ("abstained", []))

    def test_independent_named_targets_and_shared_type(self):
        items = [plate("X7", "image", (2,)), plate("Y8", "image", (3,)), plate("J8", "table", (3,))]
        for q, expected in (("Show image Y8 and X7", ["Y8", "X7"]),
                            ("Open image Y8 and table J8", ["Y8", "J8"]),
                            ("Find table J8 and images Y8 and X7", ["J8", "Y8", "X7"])):
            status, picks = select(q, items, ["J8", "X7", "Y8"])
            self.assertEqual(status, "sources")
            self.assertEqual([p.key for p in picks], expected)
        note = asset("drive gear", "drive gear: A pinion.", kind="definition")
        self.assertEqual(select("Show images X7 and the drive gear", items + [note],
                                ["X7", "drive gear"]), ("abstained", []))
        status, picks = select("Open both photos Y8 and X7", items, ["X7", "Y8"])
        self.assertEqual((status, [p.key for p in picks]), ("sources", ["Y8", "X7"]))
        for q in ("Open both photos Y8 and table J8", "Find images X7 and J8", "Find table J8 and image X7 and J9",
                  "Show image X7 and image J8", "Show image Y8 and table J8 on page 2"):
            self.assertEqual(select(q, items, ["X7", "Y8", "J8"]), ("abstained", []))

    def test_complete_shared_head_only(self):
        keys = ["bottom bypass valve", "left bypass valve", "top bypass valve", "right bypass valve"]
        items = [asset(k, k + ": A fitting.", kind="definition") for k in keys]
        q = "Locate the bypass valve"
        self.assertEqual(select(q, items[:3], keys[:3]), ("ambiguous", keys[:3]))
        self.assertEqual(select("Find the bypass valves", items[:3], keys[:3]), ("ambiguous", keys[:3]))
        for bad, pool in ((q, keys[:2]), (q, keys), ("Find the bent bypass valve", keys[:3])):
            self.assertEqual(select(bad, items[:max(3, len(pool))], pool), ("abstained", []))

    def test_no_shared_descriptive_credit_on_a_list(self):
        items = [plate("K8", "image", (1,)), plate("K9", "image", (2,))]
        items[1]["parts"][0]["quote"] = "Image K9: Amber rotor."
        for pair in ("K8 and K9", "K9 and K8"):
            for color in ("violet", "amber"):
                query = f"Show the {color} rotor photos {pair}"
                self.assertEqual(select(query, items, ["K9", "K8"]), ("abstained", []))
            status, picks = select(f"Show photos {pair}", items, ["K9", "K8"])
            self.assertEqual((status, [p.key for p in picks]), ("sources", pair.split(" and ")))

    def test_content_filters_apply_to_each_page(self):
        item = plate("K8", "image", (2, 5))
        for q, ids in (("Show all pages for the violet rotor photo", ("K8-0", "K8-1")),
                       ("Find all captions with the violet rotor photo", ("K8-0",)),
                       ("Which pages show the spindle photo?", ("K8-1",)),
                       ("Find the captions with the spindle photo", ("K8-1",))):
            status, picks = select(q, [item], ["K8"])
            self.assertEqual(status, "sources")
            self.assertEqual(picks[0].support, ids)
        for q in ("Find both captions with the spindle photo",
                  "Find both captions with the violet rotor photo",
                  "Find 2 printed pages with the spindle photo"):
            self.assertEqual(select(q, [item], ["K8"]), ("abstained", []))
        item["parts"][0]["quote"] = "Image K8: Spindle."
        status, picks = select("Find both captions with the spindle photo", [item], ["K8"])
        self.assertEqual(status, "sources")
        self.assertEqual(picks[0].support, ("K8-0", "K8-1"))
