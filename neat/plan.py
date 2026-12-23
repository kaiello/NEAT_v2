"""R50. Parse bounded facets without deciding a retrieval route."""
from dataclasses import dataclass
import re

from . import nlp


@dataclass(frozen=True)
class Target:
    text: str
    keys: tuple[str, ...]
    identifiers: tuple[str, ...]
    sources: tuple[str, ...]
    destinations: tuple[str, ...]
    frames: tuple[str, ...]
    modalities: tuple[str, ...]
    properties: tuple[str, ...]
    values: tuple[str, ...]
    units: tuple[str, ...]
    exclusions: tuple[str, ...]
    excluded_text: str


PROPERTIES = frozenset(
    "width height depth length thickness distance diameter pressure weight mass temperature "
    "voltage current amperage torque time duration speed capacity interval count quantity "
    "power wattage price cost material color colour angle clearance".split()
)
AXES = {"wide": "width", "tall": "height", "deep": "depth", "thick": "thickness",
        "heavy": "weight", "weigh": "weight", "many": "count"}
NUMBER = re.compile(r"(?<![\w.])[+-]?\d+(?:\.\d+)?(?![\d.])")
UNIT = re.compile(r"(?<![a-z])(?:" + "|".join((*nlp.UNITS.values(), *nlp.TIME_UNITS,
                                               r"hz|rpm|percent|degrees?")) + r")\b")


def distinct(items):
    return tuple(dict.fromkeys(items))


def _target(piece, inventory):
    marker = nlp.NEGATION.search(piece)
    excluded = ""
    if marker and not nlp.MISSING_SUFFIX.search(piece):
        excluded = piece[marker.end():].strip(" ,")
        piece = piece[:marker.start()].strip(" ,")
    keys = tuple(inventory.mentions(piece))
    sources, destinations, frames = [], [], []
    for match in nlp.DOCUMENT.finditer(piece):
        direction, slug = match.groups()
        if slug not in inventory.docs:
            continue
        before = piece[:match.start()].strip()
        if direction in ("in", "within") and not before and "," in piece:
            frames.append(slug)
        elif direction == "from" or (direction in ("in", "within") and any(
                re.search(re.escape(key.lower()) + nlp.ENTRY_NOUN + "$", before) for key in keys)):
            sources.append(slug)
        else:
            destinations.append(slug)
    sources.extend(sorted(k for k in inventory.owners & inventory.docs if nlp.literal(piece, k)))
    words = re.findall(r"[a-z]+", piece)
    modes = distinct(nlp.MODES[w] for w in words if w in nlp.MODES and w not in inventory.docs)
    properties = distinct(AXES.get(w, w) for w in words if w in PROPERTIES or w in AXES)
    masked = nlp.CODE.sub(" ", piece)
    units = distinct(m[0] for m in UNIT.finditer(masked)
                     if len(m[0]) > 1 or re.search(r"(?:\d|\bin)\s*$", masked[:m.start()]))
    return Target(piece, keys, tuple(m[0] for m in nlp.CODE.finditer(piece)),
                  distinct(sources), distinct(destinations), distinct(frames), modes, properties,
                  tuple(NUMBER.findall(masked)), units, tuple(inventory.mentions(excluded)), excluded)


def parse(question: str, inventory: nlp.Inventory) -> tuple[Target, ...]:
    if not isinstance(question, str) or not question.isprintable() or not 1 <= len(question) <= 240:
        return ()
    text = nlp.normalize(question).rstrip("?.!")
    if not text:
        return ()
    # Preserve a leading document frame and a single clause's comma-delimited
    # modifiers. Never let a list consume more than three independent slots.
    prefix, comma, rest = text.partition(",")
    frame = nlp.DOCUMENT.match(prefix)
    shared = bool(comma and frame and frame[2] in inventory.docs and not inventory.mentions(prefix))
    subject = rest.strip() if shared else text
    subject = re.sub(r",\s*(?=" + nlp.NEGATION.pattern + ")", " ", subject)
    pieces, strict = nlp.clauses(subject, inventory)
    if not pieces:
        if len(nlp.JOIN.split(text)) > nlp.LIMIT or len(inventory.mentions(text)) > nlp.LIMIT:
            return ()
        pieces = [subject]
    if not 1 <= len(pieces) <= nlp.LIMIT:
        return ()
    # Conjoined descriptors of one singular view remain one caption claim.
    if (len(pieces) > 1 and not strict and not inventory.mentions(subject)
            and not nlp.CODE.search(subject)
            and re.search(r"\b(?:figure|image|picture|diagram|illustration|photo|drawing)\b", pieces[0])
            and all(not (nlp.words(s) & nlp.MODES.keys() or nlp.intent.NAV_VERB.match(s))
                    for s in pieces[1:])):
        pieces = [subject]
    return tuple(_target(prefix + ", " + s if shared else s, inventory) for s in pieces)
