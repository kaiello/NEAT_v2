"""R50–R54. Public greenhouse manuals and independently specified reader expectations."""
from hashlib import sha256
from typing import Literal, TypedDict

from neat.fixtures import _draw


class Case(TypedDict):
    question: str
    mode: Literal["support", "ambiguous", "abstain"]
    expected: list[str]


type Evidence = tuple[str, int]
type Sheet = tuple[str, list[str]]


def _document(sheets: list[Sheet], entries: list[tuple]) -> tuple[dict, bytes]:
    raw = _draw(sheets)
    assets = []
    for key, kind, positions, destination in entries:
        parts = [dict(index=page, quote=sheets[page][1][line]) for page, line in positions]
        asset = dict(key=key, kind=kind, parts=parts)
        if destination is not None:
            asset["see"] = destination
        assets.append(asset)
    return dict(source=sha256(raw).hexdigest(), labels=[s[0] for s in sheets], assets=assets), raw


def bundle() -> tuple[dict, dict[str, bytes]]:
    """Render three new native originals. Recreate transport pins before each publication."""
    almanac = _document([
        ("A-12", ["wick change: See tray threading.", "winter storage: See G41.",
                  "pot sizes: See T32."]),
        ("A-13", ["shelf shade: See G12.", "water supply: See G55.",
                  "summer cover: See G42."]),
        ("A-14", ["second planting: See G27B.", "root support: See capillary bed.",
                  "sprout care: See G68."]),
    ], [
        ("wick change", "definition", [(0, 0)], "tray threading"),
        ("winter storage", "definition", [(0, 1)], "G41"),
        ("pot sizes", "definition", [(0, 2)], "T32"),
        ("shelf shade", "definition", [(1, 0)], "G12"),
        ("water supply", "definition", [(1, 1)], "G55"),
        ("summer cover", "definition", [(1, 2)], "G42"),
        ("second planting", "definition", [(2, 0)], "G27B"),
        ("root support", "definition", [(2, 1)], "capillary bed"),
        ("sprout care", "definition", [(2, 2)], "G68"),
    ])
    nursery = _document([
        ("N-4", ["tray threading: See G27A.",
                 "capillary bed: a layer of damp sand under the pots."]),
        ("N-7", ["Table T32: Starter pots.", "Green clay pot width 24 mm",
                 "Blue peat pot width 18 mm", "Red clay pot height 18 mm"]),
        ("N-8", ["Rinse the ceramic spout with clean water.",
                 "Dry the brass spout with a cotton cloth."]),
    ], [
        ("tray threading", "definition", [(0, 0)], "G27A"),
        ("capillary bed", "definition", [(0, 1)], None),
        ("T32", "table", [(1, 0), (1, 1), (1, 2), (1, 3)], None),
        ("ceramic spout", "text", [(2, 0)], None),
        ("brass spout", "text", [(2, 1)], None),
    ])
    folio = _document([
        ("F-3", ["Figure G12: Folding shade above the herb shelf."]),
        ("F-8", ["Figure G27A: Braided cotton wick under the seed tray."]),
        ("F-9", ["Figure G27A (continued): Wick loop over the rear lip."]),
        ("F-11", ["Figure G27B: Braided flax wick under the seed tray."]),
        ("F-15", ["Figure G41: Folded cork cover on a willow rack."]),
        ("F-16", ["Figure G42: Folded straw cover on a willow rack."]),
        ("F-21", ["Figure G55: Ceramic spout above a clay pot."]),
        ("F-24", ["Figure G68: Seed tray on a willow stand."]),
    ], [
        ("G12", "figure", [(0, 0)], None),
        ("G27A", "figure", [(1, 0), (2, 0)], None),
        ("G27B", "figure", [(3, 0)], None),
        ("G41", "figure", [(4, 0)], None),
        ("G42", "figure", [(5, 0)], None),
        ("G55", "figure", [(6, 0)], None),
        ("G68", "figure", [(7, 0)], None),
    ])
    manuals = {"almanac": almanac, "nursery": nursery, "folio": folio}
    doc = dict(schema=2, scope="greenhouse", edition="r1",
               documents={name: part[0] for name, part in manuals.items()})
    return doc, {name: part[1] for name, part in manuals.items()}


CASES: list[Case] = [
    Case(question="Open G27A", mode="support", expected=["G27A"]),
    Case(question="From the almanac, follow wick change to both pages in the folio.",
         mode="support", expected=["wick change"]),
    # Neither entry name nor figure number appears in these two requests.
    Case(question="Which almanac entry leads to the figure of a braided cotton wick under the seed tray?",
         mode="support", expected=["wick change"]),
    Case(question="I lost the entry name. Where in the almanac is the reference to a folded cork cover "
                  "on a willow rack?", mode="support", expected=["winter storage"]),
    Case(question="In T32, find the green clay pot listed with a width of 24 mm.",
         mode="support", expected=["T32"]),
    Case(question="Take me to the caption for the folding shade above the herb shelf.",
         mode="support", expected=["G12"]),
    Case(question="Could I get G55 and then G41, in that order?",
         mode="support", expected=["G55", "G41"]),
    Case(question="How is capillary bed defined in the nursery?",
         mode="support", expected=["capillary bed"]),
    Case(question="Where in the nursery is the line on rinsing the ceramic spout?",
         mode="support", expected=["ceramic spout"]),
    Case(question="Show G27", mode="ambiguous", expected=["G27A", "G27B"]),
    Case(question="Which figure caption mentions a braided wick under the seed tray?",
         mode="ambiguous", expected=["G27A", "G27B"]),
    Case(question="Find the blue clay pot width in T32.", mode="abstain", expected=[]),
    Case(question="Find a width of 18 mm for the green clay pot in T32.", mode="abstain", expected=[]),
    Case(question="Is the wick too loose in G27A?", mode="abstain", expected=[]),
    Case(question="Follow wick change from the nursery to the folio.", mode="abstain", expected=[]),
    Case(question="Which page in the nursery has the figure linked from winter storage in the almanac?",
         mode="abstain", expected=[]),
    Case(question="Please open G55 and the caption for G94.", mode="abstain", expected=[]),
    Case(question="Show me the continuation of G41.", mode="abstain", expected=[]),
]


# Asset keys and zero-based offsets in reader order, independent of projected IDs.
TRUTH: list[list[Evidence]] = [
    [("G27A", 0), ("G27A", 1)],
    [("wick change", 0), ("tray threading", 0), ("G27A", 0), ("G27A", 1)],
    [("wick change", 0), ("tray threading", 0), ("G27A", 0), ("G27A", 1)],
    [("winter storage", 0), ("G41", 0)],
    [("T32", 0), ("T32", 1), ("T32", 2), ("T32", 3)],
    [("G12", 0)],
    [("G55", 0), ("G41", 0)],
    [("capillary bed", 0)],
    [("ceramic spout", 0)],
    [], [],  # Both the partial ID and the underspecified caption need clarification.
    [], [],  # Color and material come from different rows. So do the width and pot.
    [],      # Visual inference.
    [], [],  # Wrong entry document, then wrong destination document.
    [], [],  # Unresolved second target and missing continuation.
]
