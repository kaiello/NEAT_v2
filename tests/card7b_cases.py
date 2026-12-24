"""R50–R54. Public development questions for a fictional museum display workshop."""
from hashlib import sha256
from typing import Literal, TypedDict

from neat.fixtures import _draw


class Case(TypedDict):
    question: str
    mode: Literal["support", "ambiguous", "abstain"]
    expected: list[str]


type Evidence = tuple[str, int]
type Sheet = tuple[str, list[str]]
type Entry = tuple[str, str, list[tuple[int, int]], str | None]


def _document(sheets: list[Sheet], entries: list[Entry]) -> tuple[dict, bytes]:
    raw = _draw(sheets)
    assets = []
    for key, kind, locations, target in entries:
        parts = [dict(index=i, quote=sheets[i][1][j]) for i, j in locations]
        asset = dict(key=key, kind=kind, parts=parts)
        if target is not None:
            asset["see"] = target
        assets.append(asset)
    return dict(source=sha256(raw).hexdigest(), labels=[s[0] for s in sheets], assets=assets), raw


def bundle() -> tuple[dict, dict[str, bytes]]:
    """Create fresh transport records and native PDFs for each local publication."""
    handbook = _document([
        ("H-2", ["case lining: See support layout.", "tag alignment: See M17.",
                 "light check: See M19."]),
        ("H-5", ["edge trim: See M35.", "drawer fitting: See M42.", "tray removal: See M43."]),
        ("H-6", ["frame sizes: See C4.", "packing list: See C6.", "front fasteners: See M51."]),
    ], [
        ("case lining", "definition", [(0, 0)], "support layout"),
        ("tag alignment", "definition", [(0, 1)], "M17"),
        ("light check", "definition", [(0, 2)], "M19"),
        ("edge trim", "definition", [(1, 0)], "M35"),
        ("drawer fitting", "definition", [(1, 1)], "M42"),
        ("tray removal", "definition", [(1, 2)], "M43"),
        ("frame sizes", "definition", [(2, 0)], "C4"),
        ("packing list", "definition", [(2, 1)], "C6"),
        ("front fasteners", "definition", [(2, 2)], "M51"),
    ])
    catalog = _document([
        ("C-3", ["support layout: See M34.", "tray stop: a block at the back of a drawer.",
                 "dust seal: a felt strip on the door.", "case lip: the raised edge of a display case."]),
        ("C-9", ["Table C4: Display frames.", "Left maple frame width 320 mm",
                 "Right oak frame width 410 mm", "Right maple frame height 320 mm"]),
        ("C-14", ["Table C6: Mounting kit.", "Long steel pegs 6", "Short bamboo pegs 4", "Felt pads 10"]),
    ], [
        ("support layout", "definition", [(0, 0)], "M34"),
        ("tray stop", "definition", [(0, 1)], None),
        ("dust seal", "definition", [(0, 2)], None),
        ("case lip", "definition", [(0, 3)], None),
        ("C4", "table", [(1, 0), (1, 1), (1, 2), (1, 3)], None),
        ("C6", "table", [(2, 0), (2, 1), (2, 2), (2, 3)], None),
    ])
    atlas = _document([
        ("A-6", ["Figure M17: White label holder on a walnut stand."]),
        ("A-8", ["Figure M19: Amber lens above the moth display."]),
        ("A-12", ["Figure M34: Blue velvet cushion beneath the fossil."]),
        ("A-13", ["Figure M34 (continued): Seam beside the brass rail."]),
        ("A-15", ["Figure M35: Red velvet cushion beneath the fossil."]),
        ("A-21", ["Figure M42: Brass rail behind the walnut drawer."]),
        ("A-25", ["Figure M43: Empty tray on a maple stand."]),
        ("A-28", ["Figure M51: Brass clips below a white label."]),
    ], [
        ("M17", "figure", [(0, 0)], None),
        ("M19", "figure", [(1, 0)], None),
        ("M34", "figure", [(2, 0), (3, 0)], None),
        ("M35", "figure", [(4, 0)], None),
        ("M42", "figure", [(5, 0)], None),
        ("M43", "figure", [(6, 0)], None),
        ("M51", "figure", [(7, 0)], None),
    ])
    manuals = {"handbook": handbook, "catalog": catalog, "atlas": atlas}
    doc = dict(schema=2, scope="museum", edition="r1",
               documents={name: pair[0] for name, pair in manuals.items()})
    return doc, {name: pair[1] for name, pair in manuals.items()}


CASES: list[Case] = [
    Case(question="Open M19", mode="support", expected=["M19"]),
    # The three starting entries are requested by destination description alone.
    Case(question="Which entry in the handbook leads to the figure of a blue velvet cushion "
                  "beneath the fossil in the atlas?", mode="support", expected=["case lining"]),
    Case(question="Find the reference from the handbook to the white label holder "
                  "on a walnut stand in the atlas.", mode="support", expected=["tag alignment"]),
    Case(question="What entry in the handbook points to the amber lens above the moth display "
                  "in the atlas?", mode="support", expected=["light check"]),
    Case(question="I'd like both original pages of Figure M34 in the atlas.",
         mode="support", expected=["M34"]),
    Case(question="Where does Table C4 list a width of 320 mm for the left maple frame?",
         mode="support", expected=["C4"]),
    Case(question="How many short bamboo pegs does Table C6 list?", mode="support", expected=["C6"]),
    Case(question="In the catalog, please look up tray stop, dust seal and case lip.",
         mode="support", expected=["tray stop", "dust seal", "case lip"]),
    Case(question="Find the caption in the atlas for a velvet cushion beneath the fossil.",
         mode="ambiguous", expected=["M34", "M35"]),
    Case(question="Show the atlas caption for a green velvet cushion beneath the fossil.",
         mode="abstain", expected=[]),
    Case(question="In Table C4, show the left maple frame with a width of 410 mm.",
         mode="abstain", expected=[]),
    Case(question="How many long bamboo pegs are in Table C6?", mode="abstain", expected=[]),
    Case(question="Does Figure M34 mean the fossil might roll off the cushion?",
         mode="abstain", expected=[]),
    Case(question="Follow case lining from the catalog to the atlas.", mode="abstain", expected=[]),
    Case(question="Open the figure in the catalog linked from tag alignment in the handbook.",
         mode="abstain", expected=[]),
    Case(question="Can I see the continuation of M35?", mode="abstain", expected=[]),
]


# Ordered evidence occurrences are specified separately from the manifest and projector.
TRUTH: list[list[Evidence]] = [
    [("M19", 0)],
    [("case lining", 0), ("support layout", 0), ("M34", 0), ("M34", 1)],
    [("tag alignment", 0), ("M17", 0)],
    [("light check", 0), ("M19", 0)],
    [("M34", 0), ("M34", 1)],
    [("C4", 0), ("C4", 1), ("C4", 2), ("C4", 3)],
    [("C6", 0), ("C6", 1), ("C6", 2), ("C6", 3)],
    [("tray stop", 0), ("dust seal", 0), ("case lip", 0)],
    [],      # The printed colors distinguish two eligible captions.
    [],      # Neither caption specifies green.
    [], [],  # The measurement and count each belong to a different row.
    [],      # An illustration does not establish a prediction.
    [], [],  # Wrong source, then wrong destination.
    [],      # Only M34 continues.
]
