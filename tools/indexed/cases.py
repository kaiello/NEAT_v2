"""R71. Public development gold. No imports from the parser, index or selector."""
from hashlib import sha256

from neat import core
from tests.bench_cases import TRUTH

from .grading import Case, Line, Owner, Release


def _bench(key, kind):
    method = "ocr" if key == "status flag" else "native"
    return tuple(Line(key, kind, *row, method) for row in TRUTH[key])


def _one(question, lines, context=(), *, status="sources"):
    key = lines[0].asset
    return Case(question, "support", (key,), ((key,),), lines, context, status=status)


def _no(*questions):
    return tuple(Case(q, "abstain", ()) for q in questions)


CLOSED = _bench("F21A", "figure")
OPEN = _bench("F21B", "figure")
IMAGE = _bench("I8", "image")
KIT = _bench("T7", "table")
INLET = _bench("inlet filter", "definition")
OUTLET = _bench("outlet filter", "definition")
LAMP = _bench("purge lamp", "definition") + _bench("ready light", "definition")
PAIR = ("F21A", "F21B")

BENCH = (
    _one("F21A", CLOSED, status="verified"),
    _one("Open table T7", KIT),
    Case("What is purge lamp?", "support", ("purge lamp",),
         (("purge lamp", "ready light"),), LAMP, status="verified"),
    Case("Show the outlet filter and the inlet filter", "support",
         ("outlet filter", "inlet filter"), (("outlet filter",), ("inlet filter",)), OUTLET + INLET),
    _one("Could you locate the shut latch drawing?", CLOSED[:1], CLOSED[1:]),
    _one("Find the figure with the locking pin on the closed latch", CLOSED[1:], CLOSED[:1]),
    _one("Which photo has the alignment target?", IMAGE),
    _one("How many foam pads are listed in T7?", KIT[:1] + KIT[2:], KIT[1:2]),
    _one("Show T7 lens caps 2", KIT[:2], KIT[2:]),
    _one("Which table lists lens caps?", KIT[:2], KIT[2:]),
    _one("Which definition mentions a mesh screen upstream of the fan?", INLET),
    _one("Locate the passage about a dry cloth to clean the mirror", _bench("lens cloth", "text")),
    _one("Which passage mentions a red flag?", _bench("status flag", "text")),
    Case("Find F21", "ambiguous", PAIR),
    Case("Which drawing has a latch?", "ambiguous", PAIR),
    *_no("Show T7 lens caps 2%", "Show T7 lens caps 2 percent",
         "What is the voltage of the lens cloth?", "How much pressure is shown on F21A?",
         "Find the figure with the closed latch on the locking pin",
         "Find the figure with the locking pin under the closed latch",
         "Show T7 lens caps 3", "How many copper screws in T7?",
         "Show the blue latch drawing", "Explain the alignment target image",
         "Find image F21B", "Open F21Z", "Show F21A and Q99", "Find the ferry schedule"),
)

DETENT = Line("detent", "definition", "book", 1, "P-1", 3, "detent: See A1.")
RED = Line("A1", "figure", "book", 1, "P-1", 4, "Figure A1: Red.")
BLUE = Line("A2", "figure", "book", 1, "P-1", 5, "Figure A2: Blue.")
NOTE = Line("beacon note", "text", "book", 27, "P-27", 2, "The amber lamp stays on before startup.")
QUALIFIED = (
    _one("Show A2", (BLUE,), status="verified"),
    _one("Find the red figure", (RED,)),
    Case("Where does detent point?", "support", ("detent",), (("detent", "A1"),), (DETENT, RED)),
    Case("switch", "ambiguous", ("A1", "A2")),
    _one("Which passage mentions the amber light before startup?", (NOTE,)),
    *_no("Show A3", "Which passage mentions the amber lamp after startup?",
         "Show the orange figure", "What is the pressure of A2?"),
)

# Separate document-role controls added after the first public rehearsal.
DOCUMENTS = (
    Case("Where does latch service from the guide point in the atlas?", "support",
         ("latch service",), (("latch service", "F21A"),), _bench("latch service", "definition") + CLOSED),
    *_no("Where does latch service point in the guide?",
         "Where does latch service from the atlas point in the guide?"),
)

# New public pairs frozen after the independent NO-GO. Keep the earlier
# measurements and their case numbering intact.
LATCH = _bench("latch service", "definition") + CLOSED
TILE = (Line("Q4", "figure", "plates", 1, None, 1, "Figure Q4: Square tile."),
        Line("Q4", "figure", "plates", 2, None, 1, "Figure Q4 (continued): Square tile reverse."))


def _redirect(question, lines):
    start, end = lines[0].asset, lines[-1].asset
    return Case(question, "support", (start,), ((start, end),), lines)


def _ordered(question, *groups):
    keys = tuple(g[0].asset for g in groups)
    return Case(question, "support", keys, tuple((k,) for k in keys), sum(groups, ()))


REVIEW = (
    _redirect("Which figure does latch service point to?", LATCH),
    _redirect("Which definition does purge lamp point to?", LAMP),
    _redirect("Which drawing does the definition latch service point to?", LATCH),
    *_no("Which definition does latch service point to?", "Which figure does purge lamp point to?",
         "Which figure does the passage latch service point to?",
         "Which figure does inlet filter point to?"),
    _one("Show all pages for the closed latch drawing", CLOSED),
    _one("Show both original pages of F21A", CLOSED),
    _one("Show the continuation of F21A", CLOSED[1:], CLOSED[:1]),
    _one("Show the continuation of Q4", TILE[1:], TILE[:1]),
    _one("Find both captions for the square tile figure", TILE),
    _one("Show the captions of F21A", CLOSED),
    _one("Show the caption of I8", IMAGE),
    _one("Show the caption of table T7", KIT[:1]),
    *_no("Show both pages of T7", "Show both pages of F21B", "Show the continuation of F21B",
         "Show the captions of lens cloth", "Show the caption of lens cloth",
         "Show all pages for the red latch drawing", "Show both original pages of I8"),
    _ordered("Show Figure F21A and F21B", CLOSED, OPEN),
    _ordered("Open image I8 and table T7", IMAGE, KIT),
    _ordered("Show table T7 and image I8", KIT, IMAGE),
    _ordered("Open figures Q4 and F21B", TILE, OPEN),
    Case("Find the filter", "ambiguous", ("inlet filter", "outlet filter")),
    *_no("Show figure F21A and T7", "Show image I8 and figure T7",
         "Open table T7 and image I99", "Find the copper filter"),
)

BOOK_REVIEW = (
    _redirect("Which figure does detent point to?", (DETENT, RED)),
    _ordered("Open figures A2 and A1", (BLUE,), (RED,)),
    _one("Show the caption of A2", (BLUE,)),
    *_no("Which definition does detent point to?", "Which figure does switch point to?",
         "Show the captions of beacon note", "Show the continuation of A2",
         "Open figure A1 and table A2"),
)


# Reviewed public originals and printed occurrences, pinned separately from
# the Search response. Preserve the pre-integration reader pins here.
_PDFS = {
    "guide": "a666dcf241500840f91ebcae8f348bc1c6523fb0f26dd2d71760fc8273ce4ff0",
    "atlas": "5c964b6adeccddf241ed2fa5b9aaaaf177f57c76e610206179191e5e90d1c072",
    "plates": "9f5a187dbe218471169b99f7aed77031db7c6ca80a7c674b22dc08973b07f312",
}
_EARLIER = Release(
    "bench", "r1", 1, "8c483533de485fe810bc1967072fc4dd9cd2216431cd72d76d00546a9468eb3e",
    {doc: (digest, digest) for doc, digest in _PDFS.items()},
    {CLOSED[0]: "ddd7e39785d288e40df3c03668e6a246cf94fe3e589e2cbe85c18c57c68b5681",
     CLOSED[1]: "17673127df7ca4b54a67109084168a6e9ec8419e9eff96d37e928150c19651ed",
     OPEN[0]: "4c014212661d7bf948f06f500b2036c5eef7fa2135b70a6da65951448216543a",
     KIT[0]: "bee55c8a33c00ece564f58c7cdb4612cd8c465361ea7bf9bb2a98f9bae2e6c42",
     TILE[0]: "efc0493c61b002d53cb57d63d19fa0f76ff53ad1acb2140af3dd32804bd66a42",
     TILE[1]: "b83025cb5fad661c79c3e6654861b2189ece2171094b881536c24cc129fc0226"},
    {KIT[1]: ("Lens caps", "2"), KIT[2]: ("Foam pads", "3")})


def _owners():
    """Independent sealed IDs from printed page order, including non-evidence titles."""
    pages = (
        ("Page G-1", "Lumen optical bench guide", *LAMP, LATCH[0]),
        ("Page G-2", *INLET, *OUTLET, *_bench("focus rail", "definition")),
        ("Page G-3", *_bench("lens cloth", "text")),
        ("Page S-1", "Lumen service atlas", CLOSED[0]), ("Page S-2", CLOSED[1]),
        ("Page S-3", *OPEN, *IMAGE), ("Page S-4", *KIT),
        ("Page 8", *_bench("status flag", "text")), (TILE[0],), (TILE[1],))
    owners = {}
    for page in pages:
        text = "\n".join(v.quote if isinstance(v, Line) else v for v in page)
        digest = sha256(text.encode()).hexdigest()
        for line in page:
            if not isinstance(line, Line):
                continue
            aid = core.identify("asset", _EARLIER.build, line.document, line.asset, line.kind)
            start = text.index(line.quote)
            loc = dict(index=line.page-1, page=line.page, label=line.label, method=line.method, line=line.line,
                       start=start, end=start+len(line.quote), quote=line.quote, text_sha256=digest,
                       document=line.document)
            eid = core.identify("evidence", aid, loc)
            if line in KIT:
                first = line == KIT[0]
                owners[line] = Owner(eid, "caption" if first else "row", "inventory",
                                     eid if first else owners[KIT[0]].evidence)
            elif line in IMAGE:
                owners[line] = Owner(eid, "caption", "printed_caption")
            elif line.kind == "figure":
                role = "continuation" if line in (CLOSED[1], TILE[1]) else "caption"
                owners[line] = Owner(eid, role, "inventory")
            else:
                owners[line] = Owner(eid, "passage")
    return owners


# The release registry assigns one owner per physical table and a printed
# caption identity to I8. Neither confers a reviewed geometric region.
BUNDLE = _EARLIER._replace(owners=_owners(), occurrences={
    **_EARLIER.occurrences, KIT[1]: _EARLIER.occurrences[KIT[0]], KIT[2]: _EARLIER.occurrences[KIT[0]],
    IMAGE[0]: "663abae1e2cd02127aee5e853666232df977a9cf05180d3ef182ab2daa5d61c0"})

BOOK = Release(
    "test", "r1", 1, "a5fca9c3d38b59a96076f6bb35bfde5d420390a8bf2c97eb153b3f824a828238",
    {"book": ("v1", "94d24f46f9b65ae8aa5b221be6012f83ca4b09ba41794ffcf212d5a3f23a2869")},
    {RED: "aea016dd0da81672d8a191424499297e0a5d5744f6205c521905e614529d9b20",
     BLUE: "65654f3c89b53874c353156f4543a7215399abea5120cd8162131b2ad1441fa4"}, {}, True)
_EDGES = {("purge lamp", "ready light"): "SEE_ALSO",
          ("latch service", "F21A"): "REFERENCES",
          ("detent", "A1"): "REDIRECT"}


def _pin(cases, release):
    for case in cases:
        via = tuple(("DIRECT",) + tuple(_EDGES[pair] for pair in zip(route, route[1:]))
                    for route in case.routes)
        status = case.status or {"ambiguous": "ambiguous", "abstain": "abstained", "support": "sources"}[case.mode]
        yield case._replace(status=status, via=via, release=release)


BENCH = tuple(_pin(BENCH, BUNDLE))
DOCUMENTS = tuple(_pin(DOCUMENTS, BUNDLE))
REVIEW = tuple(_pin(REVIEW, BUNDLE))
QUALIFIED = tuple(_pin(QUALIFIED, BOOK))
BOOK_REVIEW = tuple(_pin(BOOK_REVIEW, BOOK))


# Fresh public controls after the second independent review. Preserve all
# earlier groups and their counts. A late match needs its opener as context.
GUARDS = tuple(_pin((
    *_no("Show the closed latch figures F21A and F21B",
         "Show the closed latch figures F21B and F21A",
         "Show the open latch figures F21B and F21A",
         "Show the open latch figures F21A and F21B",
         "Show the closed latch figures F21A and Q4",
         "Open the square tile drawings Q4 and F21A"),
    _ordered("Open figures F21B and F21A", OPEN, CLOSED),
    _ordered("Show table T7 and figure F21B", KIT, OPEN),
    _one("Find the caption with the locking pin on the closed latch figure", CLOSED[1:], CLOSED[:1]),
    _one("Find the captions with the locking pin on the closed latch figure", CLOSED[1:], CLOSED[:1]),
    _one("Which pages show the locking pin on the closed latch figure?", CLOSED[1:], CLOSED[:1]),
    _one("Find all captions with the square tile reverse figure", TILE[1:], TILE[:1]),
    *_no("Find both captions with the locking pin on the closed latch figure",
         "Find two pages with the square tile reverse figure",
         "Show the pages of F21A and F21B",
         "Show the pages that latch service points to",
         "Show the locking pin continuation of figure F21A"),
    _one("Find both captions with the closed latch figure", CLOSED),
    _one("Show all original pages of the square tile figure", TILE),
), BUNDLE))
