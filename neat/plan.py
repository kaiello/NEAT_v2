"""R50. Parse bounded facets without deciding a retrieval route."""
from dataclasses import dataclass, replace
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
    alias: str = ""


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


@dataclass(frozen=True)
class Demand:
    """R56. Only document names attached to a printed route can change roles."""
    target: Target
    sources: frozenset[str]
    destinations: frozenset[str]
    redirect: bool
    continuation: bool
    pair: bool
    terms: frozenset[str]
    caption: tuple[str, ...]


def demand(target: Target, inventory: nlp.Inventory) -> Demand | None:
    text = target.text
    if (target.excluded_text or nlp.NEGATION.search(text) or nlp.BLOCK.search(text)
            or nlp.JOIN.search(text) or text.endswith(",")
            or nlp.intent.VISUAL_QUESTION.search(text) or nlp.intent.METRIC.search(text)
            or nlp.intent.THRESHOLD.search(text) or len(target.keys) > 1
            or re.search(r"\b(?:or|depict|interpretation|imply|predict|between)\b", text)):
        return None
    edge = nlp.REDIRECT.search(text)
    left = text[:edge.start()] if edge else ""
    before = {d for d in inventory.docs if nlp.literal(left, d)}
    named = {d for d in inventory.docs if nlp.literal(text, d)}
    sources = set(target.sources + target.frames) | before
    destinations = named - sources
    # An unmatched modifier before a reference describes the originating
    # entry. A match in the destination cannot discharge that obligation.
    if left:
        residual = nlp.intent.NAV_VERB.sub("", left)
        for key in target.keys:
            residual = residual.replace(key.lower(), " ")
        if nlp.words(residual) - nlp.FUNCTION - before - {"term", "entry", "definition"}:
            return None
    pair = bool(nlp.intent.PAIR.search(text))
    if not pair and re.search(r"\b(?:both|two)\b", text):
        return None
    continuation = bool(re.search(r"\b(?:continuation|continued)\b", text))
    # Roles remain bound above, independent of verb placement.
    subject = nlp._unframe(text, set(target.frames)) if target.frames else text
    subject = nlp.intent.PAIR.sub(" ", subject)
    for token in ((target.alias,) if target.alias else target.keys) + tuple(sorted(named)):
        match = nlp.literal(subject, token.lower())
        if match:
            subject = subject[:match.start()] + " " + subject[match.end():]
    subject = nlp.intent.NAV_VERB.sub("", subject.strip(" ,"))
    subject = nlp.REDIRECT.sub(" ", nlp.CODE.sub(" ", subject))
    subject = NUMBER.sub(" ", subject)
    framing = nlp.intent.NAV_WORDS | nlp.MODES.keys() | {
        "a", "an", "entry", "term", "show", "mentions", "includes", "contains", "has",
        "how", "many", "list", "lists", "listed", "row", "continuation", "continued"}
    # Keep the relative order and intervening spatial words of caption requests.
    framing -= {"display", "on"}
    caption = tuple(nlp.singular(t) for t in re.findall("[a-z0-9]+", subject)
                    if t not in framing and t not in target.units)
    terms = nlp.words(subject) - framing - set(target.units)
    terms = {nlp.singular(AXES.get(w, w)) for w in terms}
    terms |= set(target.properties) - {"count"}
    return Demand(target, frozenset(sources), frozenset(destinations), bool(edge),
                  continuation, pair, frozenset(terms), caption)


def reviewed(question: str, inventory: nlp.Inventory, aliases: dict[str, str] | None) -> tuple[Target, ...]:
    """R59. Keep the original text and unmodified roles. Bind one complete alternate name."""
    targets = parse(question, inventory)
    if not aliases or len(targets) != 1:
        return targets
    target, = targets
    if (target.keys or target.identifiers or target.modalities or target.properties or target.values
            or target.units or target.excluded_text or target.frames or target.sources):
        return targets
    # Match the whole request rather than discarding modifiers around an alias.
    text = " ".join(question.lower().split()).removesuffix("?").removesuffix(".")
    lookup = re.fullmatch(r"(?:(?:please )?(?:open|show|find|locate|retrieve|look up)|what is) "
                          r"([a-z]+(?: [a-z]+){0,3}?)(?: in (?:the )?([a-z][a-z0-9-]*))?", text)
    if not lookup or lookup[1] not in aliases:
        return targets
    key = aliases[lookup[1]]
    asset = inventory.by_key.get(key)
    if (not asset or asset["kind"] != "definition" or "see" in asset or
            (lookup[2] and lookup[2] != asset.get("document"))):
        return ()
    return (replace(target, keys=(key,), alias=lookup[1]),)
