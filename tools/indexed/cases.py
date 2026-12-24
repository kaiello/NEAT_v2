"""R71. Public development gold. No imports from the parser, index or selector."""
from tests.bench_cases import TRUTH

from .grading import Case, Line


def _bench(key, kind):
    method = "ocr" if key == "status flag" else "native"
    return tuple(Line(key, kind, *row, method) for row in TRUTH[key])


def _one(question, lines, context=()):
    key = lines[0].asset
    return Case(question, "support", (key,), ((key,),), lines, context)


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
    _one("F21A", CLOSED),
    _one("Open table T7", KIT),
    Case("What is purge lamp?", "support", ("purge lamp",),
         (("purge lamp", "ready light"),), LAMP),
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
    _one("Show A2", (BLUE,)),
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
