"""Card 8. Two public editions of a fictional pottery course and independent lookup truth."""
from hashlib import sha256
from typing import Literal, TypedDict

from neat.fixtures import _draw


class Case(TypedDict):
    question: str
    mode: Literal["support", "abstain"]
    expected: list[str]


type Evidence = tuple[str, int]
type Sheet = tuple[str, list[str]]
type Entry = tuple[str, str, str, int, str | None]


def _document(sheets: list[Sheet], entries: list[Entry]) -> tuple[dict, bytes]:
    raw = _draw(sheets)
    labels = [label for label, _ in sheets]
    assets = []
    for key, kind, label, line, target in entries:
        page = labels.index(label)
        part = dict(index=page, quote=sheets[page][1][line])
        asset = dict(key=key, kind=kind, parts=[part])
        if target is not None:
            asset["see"] = target
        assets.append(asset)
    return dict(source=sha256(raw).hexdigest(), labels=labels, assets=assets), raw


def bundle(edition: str = "r1") -> tuple[dict, dict[str, bytes]]:
    """Regenerate the release. The workshop PDF stays byte-identical across editions."""
    if edition not in ("r1", "r2"):
        raise ValueError("unsupported pottery edition")
    sheets = [
        ("L-1", ["kiln shelf: Also called firing slab.", "clay paddle: Also called forming spatula."]),
        ("L-4", ["glaze sieve: Also called slip strainer."]),
        ("L-8", ["bisque: porous pottery after the first firing.", "handle jig: See P62."]),
    ]
    if edition == "r2":
        sheets[0] = ("L-1", ["kiln shelf: Also called hearth tile.",
                             "clay paddle: a wooden tool for shaping vessels."])
        sheets.insert(1, ("L-2", ["Revised terminology for the pottery course."]))
    lexicon = _document(sheets, [
        ("kiln shelf", "definition", "L-1", 0, None),
        ("clay paddle", "definition", "L-1", 1, None),
        ("glaze sieve", "definition", "L-4", 0, None),
        ("bisque", "definition", "L-8", 0, None),
        ("handle jig", "definition", "L-8", 1, "P62"),
    ])
    workshop = _document([
        ("W-5", ["trimming loop: Also called ribbon scraper."]),
        ("W-7", ["Figure P62: Mug handle jig with rounded supports."]),
    ], [
        ("trimming loop", "definition", "W-5", 0, None),
        ("P62", "figure", "W-7", 0, None),
    ])
    doc = dict(schema=2, scope="pottery", edition=edition,
               documents={"lexicon": lexicon[0], "workshop": workshop[0]})
    return doc, {"lexicon": lexicon[1], "workshop": workshop[1]}


# These candidates have no authority to select evidence or grant access.
PROPOSALS = [
    dict(alias="firing slab", key="kiln shelf"),
    dict(alias="forming spatula", key="clay paddle"),
    dict(alias="slip strainer", key="glaze sieve"),
    dict(alias="ribbon scraper", key="trimming loop"),
]
PROPOSALS2 = [
    dict(alias="hearth tile", key="kiln shelf"),
    dict(alias="slip strainer", key="glaze sieve"),
    dict(alias="ribbon scraper", key="trimming loop"),
]


CASES: list[Case] = [
    Case(question="Open firing slab", mode="support", expected=["kiln shelf"]),
    Case(question="What is forming spatula?", mode="support", expected=["clay paddle"]),
    Case(question="Show slip strainer", mode="support", expected=["glaze sieve"]),
    Case(question="Please look up ribbon scraper", mode="support", expected=["trimming loop"]),
    Case(question="Find slip strainer in the lexicon", mode="support", expected=["glaze sieve"]),
    Case(question="Locate firing slab", mode="support", expected=["kiln shelf"]),
    Case(question="What is bisque?", mode="support", expected=["bisque"]),
    Case(question="Open handle jig", mode="support", expected=["handle jig"]),
    Case(question="Open porcelain comb", mode="abstain", expected=[]),
    Case(question="Show the brass firing slab", mode="abstain", expected=[]),
    Case(question="How wide is the slip strainer?", mode="abstain", expected=[]),
    Case(question="Find ribbon scraper in the lexicon", mode="abstain", expected=[]),
    Case(question="Open firing slab and porcelain comb", mode="abstain", expected=[]),
    Case(question="What does P62 reveal about the strength of the handle?", mode="abstain", expected=[]),
    Case(question="Show the figure for forming spatula", mode="abstain", expected=[]),
    Case(question="Find hearth tile in the lexicon", mode="abstain", expected=[]),
]


# Independent r1 expectations, in reading order with zero-based part offsets.
TRUTH: list[list[Evidence]] = [
    [("kiln shelf", 0)],
    [("clay paddle", 0)],
    [("glaze sieve", 0)],
    [("trimming loop", 0)],
    [("glaze sieve", 0)],
    [("kiln shelf", 0)],
    [("bisque", 0)],
    [("handle jig", 0), ("P62", 0)],
    [], [], [], [], [], [], [], [],
]
