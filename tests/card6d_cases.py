"""R50–R54. Public development questions and source truth for a fictional sample loom."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Literal, NotRequired, TypedDict

from reportlab.pdfgen.canvas import Canvas

from neat.core import canonical


class Case(TypedDict):
    question: str
    mode: Literal["support", "ambiguous", "abstain"]
    expected: list[str]


class Part(TypedDict):
    index: int
    quote: str


class Asset(TypedDict):
    kind: Literal["definition", "figure", "image", "table", "text"]
    key: str
    parts: list[Part]
    see: NotRequired[str]


class Document(TypedDict):
    labels: list[str]
    assets: list[Asset]
    source: str


type Evidence = tuple[str, int]

# Explicit evidence offsets, independent of PDF construction and graph traversal.
# Table questions require the entire table, even when only one row answers them.
_GUIDES = [
    ("T88", 0), ("T88", 1), ("T88", 2), ("T88", 3), ("T88", 4),
    ("T88", 5), ("T88", 6), ("T88", 7), ("T88", 8), ("T88", 9),
]
_SPARES = [("K52", 0), ("K52", 1), ("K52", 2), ("K52", 3)]
_REGISTER = [("F27", 0), ("F27", 1)]


def _support(question: str, seeds: list[str], parts: list[Evidence]) -> tuple[Case, list[Evidence]]:
    return Case(question=question, mode="support", expected=seeds), parts.copy()


def _tie(question: str, *choices: str) -> tuple[Case, list[Evidence]]:
    return Case(question=question, mode="ambiguous", expected=list(choices)), []


def _absent(question: str) -> tuple[Case, list[Evidence]]:
    return Case(question=question, mode="abstain", expected=[]), []


_MATRIX = [
    _support("How does the primer define reed pitch?", ["reed pitch"], [("reed pitch", 0)]),
    _support("Give me the definition of tension shoe in the ledger.",
             ["weft tension shoe"], [("weft tension shoe", 0)]),
    _support("Compare the weft and warp tension shoes.",
             ["weft tension shoe", "warp tension shoe"],
             [("weft tension shoe", 0), ("warp tension shoe", 0)]),
    _support("Can I see both original pages of Figure F27?", ["F27"], _REGISTER),
    _support("Follow cloth index from the primer to the figure in the atlas.",
             ["cloth index"], [("cloth index", 0), ("pick register", 0), *_REGISTER]),
    _support("Which table in the ledger does the spare kit note from the primer refer to?",
             ["spare kit"], [("spare kit", 0), *_SPARES]),
    _support("What width in mm is listed for the upper maple guide in T88?", ["T88"], _GUIDES),
    _support("In Table T88, how wide is the lower maple guide, excluding the upper guide?",
             ["T88"], _GUIDES),
    _support("How many brass bobbins are listed in K52?", ["K52"], _SPARES),
    _support("Find the figure caption for the ash shuttle cradle.", ["F31B"], [("F31B", 0)]),
    _support("Open the image of the empty spool rack in the atlas.", ["M59"], [("M59", 0)]),
    _support("Where is the passage about a violet chalk stripe under the storage tray?",
             ["morning run"], [("morning run", 0)]),
    _support("Find the text about a copper tally beneath the sample board.",
             ["evening run"], [("evening run", 0)]),
    _support("Show Image M42 and Table K52.", ["M42", "K52"], [("M42", 0), *_SPARES]),
    _support("Look up reed pitch and open Figure F27.", ["reed pitch", "F27"],
             [("reed pitch", 0), *_REGISTER]),
    _support("I'd like the continuation of F27, please.", ["F27"], _REGISTER),
    _support("Show F31C, F31A and F31B.", ["F31C", "F31A", "F31B"],
             [("F31C", 0), ("F31A", 0), ("F31B", 0)]),
    _support("Quote the caption of Image M42 verbatim.", ["M42"], [("M42", 0)]),

    _tie("What is a tension shoe?", "warp tension shoe", "weft tension shoe"),
    _tie("Show F31.", "F31A", "F31B", "F31C"),
    _tie("Which figure has a shuttle cradle in its caption?", "F31A", "F31B", "F31C"),
    _tie("Find the image captioned Empty spool rack.", "M42", "M59"),
    _tie("Where can I open the original page for the empty spool rack image?", "M42", "M59"),

    _absent("What is the width of the upper birch guide in T88?"),
    _absent("Give me the height in mm of the lower maple guide in T88."),
    _absent("Which row of Table T88 lists the upper maple guide width as 17 mm?"),
    _absent("How much does the upper maple guide weigh in grams according to T88?"),
    _absent("How many steel bobbins are there in Table K52?"),
    _absent("Find the definition of reed pitch in the atlas."),
    _absent("Follow cloth index from the ledger to the figure in the atlas."),
    _absent("Follow cloth index from the primer to the figure in the ledger."),
    _absent("Show the evening run passage about the violet chalk stripe."),
    _absent("Can I have the continuation page for Image M59?"),
    _absent("Show the oak shuttle cradle figure, excluding F31A."),
    _absent("Open Figure F27 and give me the brass bobbin diameter from K52."),
    _absent("Which way does the shuttle move in Figure F31C?"),
]
CASES: list[Case] = [case for case, _ in _MATRIX]
TRUTH: list[list[Evidence]] = [parts for _, parts in _MATRIX]


def _part(page: int, line: str) -> Part:
    return Part(index=page, quote=line)


def _primer() -> list[Asset]:
    return [
        Asset(key="reed pitch", kind="definition", parts=[
            _part(0, "reed pitch: the distance between the centers of adjacent reed slots.")]),
        Asset(key="warp tension shoe", kind="definition", parts=[
            _part(0, "warp tension shoe: the pad that steadies the warp beam.")]),
        Asset(key="cloth index", kind="definition", see="pick register", parts=[
            _part(0, "cloth index: See pick register.")]),
        Asset(key="spare kit", kind="text", see="K52", parts=[
            _part(0, "For the spare kit inventory, see Table K52.")]),
        Asset(key="morning run", kind="text", parts=[
            _part(1, "During the morning run the weaver keeps a strip of plain cloth beside the loom. "
                  "The strip carries a sample of each yarn beside a note of the reed pitch. "
                  "The shift book records the order in which the samples were woven and the color of each spool. "
                  "The last sample has a violet chalk stripe under the storage tray.")]),
        Asset(key="M42", kind="image", parts=[_part(1, "Image M42: Empty spool rack.")]),
    ]


def _ledger() -> list[Asset]:
    return [
        Asset(key="weft tension shoe", kind="definition", parts=[
            _part(0, "weft tension shoe: the pad that steadies the weft bobbin.")]),
        Asset(key="pick register", kind="definition", see="F27", parts=[
            _part(0, "pick register: See F27.")]),
        Asset(key="evening run", kind="text", parts=[
            _part(0, "During the evening run the weaver keeps a strip of plain cloth beside the loom. "
                  "The strip carries a sample of each yarn beside a note of the reed pitch. "
                  "The shift book records the order in which the samples were woven and the color of each spool. "
                  "The last sample has a copper tally beneath the sample board.")]),
        Asset(key="K52", kind="table", parts=[
            _part(0, "Table K52: Spare kit inventory."),
            _part(0, "Brass bobbins 12"),
            _part(0, "Steel hooks 6"),
            _part(0, "Wooden bobbins 8")]),
        Asset(key="T88", kind="table", parts=[
            _part(1, "Table T88: Guide dimensions."),
            _part(1, "Upper maple guide width 14 mm"),
            _part(1, "Lower maple guide width 17 mm"),
            _part(1, "Lower birch guide width 19 mm"),
            _part(1, "Upper beech guide height 12 mm"),
            _part(2, "Table T88 (continued): Guide dimensions."),
            _part(2, "Upper maple guide depth 9 mm"),
            _part(2, "Lower maple guide depth 8 mm"),
            _part(2, "Lower birch guide height 23 mm"),
            _part(2, "Lower beech guide height 16 mm")]),
    ]


def _atlas() -> list[Asset]:
    return [
        Asset(key="F27", kind="figure", parts=[
            _part(0, "Figure F27: Pick register dial."),
            _part(1, "Figure F27 (continued): Reset lever.")]),
        Asset(key="F31A", kind="figure", parts=[_part(2, "Figure F31A: Oak shuttle cradle.")]),
        Asset(key="F31B", kind="figure", parts=[_part(2, "Figure F31B: Ash shuttle cradle.")]),
        Asset(key="F31C", kind="figure", parts=[_part(2, "Figure F31C: Elm shuttle cradle.")]),
        Asset(key="M59", kind="image", parts=[_part(3, "Image M59: Empty spool rack.")]),
    ]


def _illustration(pdf: Canvas, caption: str, y: int) -> None:
    if caption.startswith("Image "):
        pdf.rect(40, y - 43, 150, 6)
        for x in range(53, 190, 25):
            pdf.rect(x, y - 37, 4, 25)
    elif "shuttle cradle" in caption:
        pdf.roundRect(40, y - 43, 170, 30, 12)
        pdf.ellipse(50, y - 38, 200, y - 18)
    elif "dial" in caption:
        pdf.circle(64, y - 30, 19)
        pdf.line(64, y - 30, 73, y - 15)
    else:
        pdf.circle(64, y - 36, 7)
        pdf.line(71, y - 36, 148, y - 17)
        pdf.circle(155, y - 16, 7)


def _render(labels: list[str], assets: list[Asset]) -> bytes:
    # Wide register sheets keep each paragraph on a single native line.
    stream = BytesIO()
    pdf = Canvas(stream, pagesize=(1320, 500), invariant=1, pageCompression=1)
    for index, label in enumerate(labels):
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(36, 460, f"Page {label}")
        y = 410
        for asset in assets:
            for part in asset["parts"]:
                if part["index"] != index:
                    continue
                line = part["quote"]
                # Docling uses a half-em advance for these built-in font glyphs.
                pdf.setFont("Helvetica", 8 if len(line) > 256 else 14)
                pdf.drawString(36, y, line)
                if asset["kind"] in ("figure", "image"):
                    _illustration(pdf, line, y)
                y -= 60
        pdf.showPage()
    pdf.save()
    return stream.getvalue()


def pack(root: Path) -> None:
    """Write a fresh transport directory, never replacing an existing pack."""
    root.mkdir()
    folder = root / "pdfs"
    folder.mkdir()
    documents: dict[str, Document] = {}
    for name, labels, assets in (
        ("primer", ["P-7", "P-8"], _primer()),
        ("ledger", ["L-11", "L-12", "L-13"], _ledger()),
        ("atlas", ["A-21", "A-22", "A-23", "A-24"], _atlas()),
    ):
        raw = _render(labels, assets)
        (folder / f"{name}.pdf").write_bytes(raw)
        documents[name] = Document(labels=labels, assets=assets, source=sha256(raw).hexdigest())
    manifest = dict(schema=2, scope="loom", edition="r1", documents=documents)
    (root / "manifest.json").write_bytes(canonical(manifest))
    (root / "cases.json").write_bytes(canonical(CASES))
