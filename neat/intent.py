"""R34-R37. Contextual retrieval within one already authorized inventory."""
from collections import Counter
from math import isfinite, log1p
import re

from .core import require


EMPTY = ("abstained", [])
WORD = re.compile(r"[a-z0-9]+")
STOP = set("""
a an the what which that where is was are were be of at by does do did for with from
in on as it and or before can how this give show me find get please you tell when term
called have has should to its during about my between look up title caption figure
drawing picture illustration diagram table view image glossary definition
""".split())
NORMAL = {"overhead": "above", "deep": "depth", "wide": "width", "high": "height",
          "heavy": "weight", "long": "length", "tall": "height", "smaller": "small",
          "counted": "count", "counting": "count", "shortest": "short", "longest": "long"}
MEASURE = re.compile(r"\bhow (deep|wide|high|heavy|tall|thick|small|far)\b")
METRIC = re.compile(r"\b(?:average|maximum|minimum|median|total|mean|highest|lowest|"
                    r"shortest|longest|largest|smallest|most|fewest|least)\b")
# These modifiers cannot be inferred by a high similarity score.
DIRECTIONS = set("north south east west upper lower left right front rear outer inner".split())
ORDINAL = re.compile(r"\b([a-z]+) (one|two|three|four|five|six|seven|eight|nine|ten|\d+)\b")
NUMERIC = re.compile(r"(?<![a-z0-9])\d+(?:\.\d+)?\b")
CAPTION = re.compile(r"\bcaption\b")
COUNTED = re.compile(r"\bhow many (.+?) did (.+?) (?:count|record|report|list|contain|have)\b")
# Ask for a named definition, never for an interpretation of an illustration.
MEANING = re.compile(r"what does (?:the )?(?:term )?(.+?) mean")


def tokens(text):
    for word in WORD.findall(text.lower()):
        if word in STOP:
            continue
        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("s") and len(word) > 3 and not word.endswith(("ss", "us", "is")):
            word = word[:-1]
        if word not in STOP:
            yield NORMAL.get(word, word)


def _add_ranks(out, scores, floor):
    # Over-fetch before selecting one result. Equal scores share a rank.
    last = None
    for position, (key, value) in enumerate(sorted(scores.items(), key=lambda p: (-p[1], p[0])), 1):
        if value < floor or (position > 8 and value != last):
            break
        if value != last:
            rank, last = position, value
        out[key] += 1 / (60 + rank)


def fuse(text, documents, scores):
    """BM25 (k1=1.2, b=.75) and optional exact E5 ranks by stable asset key."""
    if not documents:
        return []
    counts = {k: Counter(tokens(v)) for k, v in documents.items()}
    lengths = {k: c.total() for k, c in counts.items()}
    n = len(counts)
    mean = sum(lengths.values()) / n or 1
    bm = Counter()
    for token in sorted(set(tokens(text))):
        df = sum(token in c for c in counts.values())
        idf = log1p((n - df + .5) / (df + .5))
        for key, c in counts.items():
            if token in c:
                norm = 1.2 * (.25 + .75 * lengths[key] / mean)
                bm[key] += idf * 2.2 * c[token] / (c[token] + norm)
    fused = Counter()
    _add_ranks(fused, bm, 0.)
    if scores is not None:
        require(scores.keys() == documents.keys() and all(
            type(s) in (int, float) and isfinite(s) and -1 <= s <= 1 for s in scores.values()))
        _add_ranks(fused, scores, .79)
    return sorted(fused.items(), key=lambda p: (-p[1], p[0]))


def _lookup(keys):
    return "sources", [(k, "reference") for k in keys]


def _terms(text, pool):
    """An explicit discriminator can precede or follow the common name."""
    if not re.match(r"which\b", text) or not re.search(r"\b(?:term|definition)\b", text):
        return None
    if re.search(r"\b(?:point|link|refer|lead|send)s?\b", text):
        return None
    request = set(tokens(text)) - {"cover", "apply", "here", "being", "asked", "fit"}
    if not request:
        return None
    choices = sorted(a["key"] for a in pool if a["kind"] == "definition" and "see" not in a
                     and request <= set(tokens(a["key"])))
    if len(choices) == 1:
        return "candidates", [(choices[0], "lexical")]
    if 2 <= len(choices) <= 3:
        return "ambiguous", choices
    if choices or re.search(r"\b(?:covers?|applies|fits?)\b", text):
        return EMPTY
    return None


def _comparison(text, pool):
    pair = re.fullmatch(r"(?:is|are) (?:the )?(.+?) (?:the )?same as (?:the )?(.+)", text)
    if not pair:
        return None
    names = {a["key"].lower(): a["key"] for a in pool}
    if pair[1] == pair[2] or any(p not in names for p in pair.groups()):
        return EMPTY
    return _lookup([names[p] for p in pair.groups()])


def count_object(text, rows):
    """Bind the counted object and the reporting group to the same numeral."""
    match = COUNTED.search(text)
    if not match:
        return None
    subject, group = (set(tokens(part)) for part in match.groups())
    if not subject or not group:
        return False
    for row in rows:
        if not group <= set(tokens(row)):
            continue
        # Do not confuse a second numeral (e.g. elapsed days) with
        # the object counted by the verb. Leave labels outside the match.
        value = re.search(r"\b(?:counted|recorded|reported|listed|contained|had)\s+\d+\s+"
                          r"([a-z -]+?)(?=\s+(?:across|over|in|of|on|per|at|for|and)\b|[.,;]|$)", row)
        if value and subject <= set(tokens(value[1])):
            return True
    return False


FIELD = re.compile(r"\b(?:what|which) (?:is |are )?(?:the )?(?:average |maximum |minimum )?"
                   r"([a-z]+(?: [a-z]+)?)(?: (?:is|are) (?:listed|given|reported|shown))?"
                   r" (?:of|for) (?:a |the |an )?(.+)$")
DIMENSION = re.compile(r"\b(?:length|width|height|thickness|depth|diameter|distance)\b")
THRESHOLD = re.compile(r"\b(?:above|below|over|under|than|least|most) \d")
BINDERS = {"above", "below", "under", "over", "than", "least", "most", "equal"}

# Navigation is a request for existing evidence. Remove verbs only in command
# position so that "open the caption" never cancels "the open cabinet".
NAV_VERB = re.compile(
    r"^(?:please[ ,]+)?(?:(?:can|could|would|will|may) (?:you|i) (?:please |kindly )?)?"
    r"(?:(?:i need|i want|i'd like|i would like) to )?"
    r"(?:take me to|bring up|pull up|go to|turn to|point me to|link (?:me )?to|"
    r"show|get|give|display|read(?: back)?|open|locate|list|find|retrieve|fetch|return|quote|follow|"
    r"look up|compare|see|provide|print|i need|i want|i'd like|i would like)\b(?: me)?\s*")
HOST_VERB = r"(?:contains?|carries|carry|holds?|has|have|includes?)"
PAGE = re.compile(r"\b(?:pages?|captions?|continuation|continued)\b")
PAIR = re.compile(r"\b(?:both|two|2) (?:original |printed )?(?:pages|captions)\b")
# A direct request to interpret an image cannot be established by its caption.
VISUAL_QUESTION = re.compile(
    r"\bwhat (?:does|is|are)\b.*\b(?:show|shows|shown|pictured|happening|visible|"
    r"depict|symboli[sz]e|imply|signify|represent|illustrate|convey)\b")
NAV_WORDS = set("""
me i you could would do have can please where what which is are was were into
the its original printed full entire all page pages caption captions
find see display on in of from to at for with within and by as does link links
""".split())


# A final navigation command with no new subject belongs to the current
# target. Leave the requested cardinality and continuation checks intact.
NAV_TAIL = re.compile(
    r" and (?:please )?(?:open|show|display|read(?: back)?|retrieve|list|give)(?: me)? "
    r"(?=((?:the |both |two |2 |all )?(?:original |printed )?(?:pages?|captions?)|"
    r"(?:the |its )?continuation)$)")


def page_request(text):
    """One source can supply a caption and its original page together."""
    text = NAV_TAIL.sub(" ", text)
    return re.sub(r"\b(pages?|captions?) and (?:the |its )?(?=(?:printed |original )?"
                  r"(?:captions?|pages?)\b)", r"\1 ", text)


def visual_match(text, chain, kinds, docs):
    """Check navigation and any remaining qualifiers against this asset only."""
    source, target = chain[0], chain[-1]
    key = source["key"]
    if re.search(r"\bor\b|\bpages? (?:number )?\d", text):
        return False
    # A table can have many rows on one page. Only a verified caption
    # starting a different physical page constitutes a continuation.
    parts = target["parts"]
    prefix = f'{target["kind"].title()} {target["key"]} (continued): '
    captions = [parts[0]] + [p for p in parts[1:] if p["quote"].startswith(prefix)
                            and p.get("page") != parts[0].get("page")]
    phrases = [part["quote"] for part in captions]
    if PAIR.search(text):
        if len({p.get("page") for p in captions}) != 2:
            return False
        text = PAIR.sub("pages", text)
    if re.search(r"\b(?:continuation|continued)\b", text):
        if len(phrases) < 2:
            return False
        # "Including" requests both parts, but any descriptive words
        # still have to occur together on one actual caption.
        if not re.search(r"\bincluding (?:its |the )?(?:continuation|continued)\b", text):
            phrases = phrases[1:]
        text = re.sub(r"\b(?:including (?:its |the )?)?(?:continuation|continued)\b", " ", text)

    # Keep ID punctuation intact and remove exactly one mention. A named
    # document is only structural in the matching prepositional phrase.
    name = re.escape(key.lower())
    if len(chain) > 1 and "document" in source:
        name = "(?:" + re.escape(source["document"].lower()) + " )?" + name
    text = re.sub(r"(?<![\w(-])" + name + r"(?![\w()-])", " ", text, count=1)
    if len(chain) > 1:
        text = re.sub(r"\b(?:referenced|cited|linked) by\b|\b(?:point|refer|reference|lead|send)s?\b",
                      " ", text)
        text = re.sub(r"\b(?:entry|note|instruction|term|definition|that|it|under|list)\b", " ", text)
        text = re.sub(r"^(?:i'm|i am|we're|we are) (?:working|reading|looking) (?=from |in )", "", text)
    for doc in sorted(docs):
        text = re.sub(r"\b(?:(?:from|in|within|to|into) (?:the )?|of the )" + re.escape(doc) + r"\b", " ", text)
    text = re.sub(r",\s*(?:please|thanks|thank you)$", "", text)
    text = NAV_VERB.sub("", text.strip(" ,"))
    text = re.sub(r"\b(?:still current|current (?:edition|revision))\b", "", text)
    # Normalize the two output fields in context, never "label" or
    # "number" on its own. A visual detail still needs caption support.
    if re.search(r"\bpages? labels?\b", text) and any(
            "label" in p and p["label"] is None for p in captions):
        return False
    text = re.sub(r"\b(?:exact|literal|verbatim) (?=(?:(?:printed|original|full|entire) )*captions?\b)",
                  "", text)
    text = re.sub(r"\b(?:(?:printed|physical|original|pdf|viewer) )*"
                  r"pages?\b(?: (?:numbers?|labels?|links?)\b)?", "page", text)
    text = re.sub(r"\bpage\s+" + HOST_VERB + r"\b", "page", text)
    if re.search(r"\bcaptions?\b", text):
        text = re.sub(r"\b(?:word for word|say|says|read|reads|wording|text|verbatim)\b", "", text)
    residual = set(WORD.findall(text)) - NAV_WORDS - kinds
    # A continuation cannot lend one of its words to a different caption.
    return any(residual <= set(WORD.findall(q.partition(":")[2].lower())) for q in phrases)


def group_labels(text):
    return {f"{n} {v}" for n, v in ORDINAL.findall(text) if n not in STOP | BINDERS}


# Restrict removals to question framing. A "record" or "measure" may
# itself name the requested object. Never drop an arbitrary subject noun.
TABLE_FRAME = re.compile(
    r"\bhow (?:many|much)\b|\b(?:count|quantity|qty|number) (?:of|for)\b"
    r"|\b(?:listed|recorded|reported|measured|specified|given|shown|supplied)"
    r"(?= (?:for|by|in|on|at|as)\b)"
    r"|^(?:please )?(?:list|report|give|specify)\b")


def table_question(text, table):
    """Strip only verbs in a literal table question, never a field named 'record'."""
    name = re.escape(table["key"].lower())
    active = (r"\b(?:does|did) (?:the )?(?:table )?" + name
              + r" (?:list|record|report|show|give|specify)(?= (?:for|in|on|at)\b)")
    text = re.sub(active, " ", text)
    if text.startswith("how long "):
        text = re.sub(r"\b(?:lasts?|takes?)(?= (?:in|on|for|at)\b|$)", " ", text)
    return text


def table_fields(text, chain):
    """A named non-numeric field and all its qualifiers must share one line."""
    table = chain[-1]
    content = table_question(text, table)
    content = re.sub(r"\b(?:still current|current (?:edition|revision))\b", " ", content)
    content = NAV_VERB.sub("", content)
    for asset in chain:
        content = re.sub(r"(?<![\w(-])" + re.escape(asset["key"].lower()) + r"(?![\w()-])",
                         " ", content)
    content = TABLE_FRAME.sub(" ", content)
    needed = set(tokens(content))
    if not needed:
        return True
    labels = group_labels(content)
    return any(needed <= set(tokens(line)) and all(
        re.search(r"\b" + re.escape(label) + r"\b", line, re.I) for label in labels)
        for part in table["parts"] for line in part["quote"].splitlines())


def table_evidence(text, chain, check_units, unit_request, dimensions):
    """Test a whole measured request on one row, including literal-ID routes."""
    table = chain[-1]
    parts = table["parts"]
    header = set(tokens(parts[0]["quote"].lower()))
    # Remove operators before normalization so e.g. a literal "small"
    # qualifier survives when "smallest" is the requested operation.
    content = THRESHOLD_VALUE.sub(" ", table_question(text, table))
    content = METRIC.sub(" ", unit_request.sub(" ", content))
    content = re.sub(r"\bhow long\b", " ", content)
    for asset in chain:
        content = re.sub(r"(?<![\w(-])" + re.escape(asset["key"].lower()) + r"(?![\w()-])",
                         " ", content)
    labels = group_labels(content)
    # These dimensions still have to pass check_units on this exact row.
    # Never infer a spatial axis from a length unit.
    needed = set(tokens(TABLE_FRAME.sub(" ", content))) - BINDERS - dimensions - {"more", "less", "them"}
    counted = re.search(r"\b(?:counted|recorded) the (?:most|fewest) ([a-z]+)", text)
    for part in parts[1:]:
        for line in part["quote"].splitlines():
            row = line.lower()
            if not NUMERIC.search(row):
                continue
            pool = header | set(tokens(row))
            if any(len(word) < 4 or not {word + ("d" if word.endswith("e") else "ed"),
                                        word.removesuffix("e") + "ing"} & pool
                   for word in needed - pool):
                continue
            if any(not re.search(r"\b" + re.escape(label) + r"\b", row) for label in labels):
                continue
            if counted and not re.search(r"\b(?:counted|recorded) \d+ " + counted[1] + r"\b", row):
                continue
            if check_units(text, [dict(table, parts=[{"quote": line}])]):
                return True
    return False


THRESHOLD_VALUE = re.compile(r"\b(?:above|below|over|under|than|least|most) \d+(?:\.\d+)?\b")


def _printed_superlative(text, asset, query, body):
    if asset["kind"] != "definition":
        return False
    ops = set(METRIC.findall(text))
    if not ops <= {"highest", "lowest", "shortest", "longest", "largest", "smallest"}:
        return False
    passage = " ".join(p["quote"].lower() for p in asset["parts"])
    # Allow a regular progressive inflection, never an arbitrary prefix.
    return ops <= set(WORD.findall(passage)) and all(
        word in body or word + "ing" in body for word in query)


def _captions(asset, query):
    """Only the printed caption body can anchor an ID-less request."""
    if asset["kind"] in ("figure", "image", "table"):
        prefix = asset["kind"].title() + " " + asset["key"]
        for part in asset["parts"]:
            label, _, body = part["quote"].partition(":")
            if label in (prefix, prefix + " (continued)") and query <= set(tokens(body)):
                yield body


def _anchored(text, asset, query, caption, supports):
    lines = [part["quote"].lower() for part in asset["parts"]]
    body = set(tokens(" ".join(lines)))
    common = query & body
    if not query or len(common) < min(2, len(query)) or len(common) * 2 < len(query):
        return False
    if not (query & DIRECTIONS) <= body:
        return False
    if caption:
        # A row or a continuation cannot supply a missing caption word.
        return any(_captions(asset, query)) and supports(text, [asset])
    if asset["kind"] in ("figure", "image"):
        return False
    if asset["kind"] == "table":
        return supports(text, [asset])
    if MEASURE.search(text) or DIMENSION.search(text) or THRESHOLD.search(text):
        needed = set(tokens(THRESHOLD_VALUE.sub(" ", text))) - BINDERS - {
            "more", "less", "minimum", "maximum", "them"}
        return any(NUMERIC.search(line) and needed <= set(tokens(line))
                   and supports(text, [dict(asset, parts=[part])])
                   for part, line in zip(asset["parts"], lines))
    if METRIC.search(text):
        field = re.search(r"\b(?:average|median) ([a-z]+)\b", text)
        if field and not set(tokens(field[1])) <= body:
            return False
        if not any(NUMERIC.search(row) for row in lines):
            return _printed_superlative(text, asset, query, body)
        counted = re.search(r"\b(?:counted|recorded) the (?:most|fewest) ([a-z]+)", text)
        if counted and not any(re.search(r"\b(?:counted|recorded) \d+ " + counted[1] + r"\b", row)
                               for row in lines):
            return False
    return supports(text, [asset])


def _passage(text, pool, ranker, supports, caption):
    query = set(tokens(text))
    docs = {a["key"]: " ".join(p["quote"] for p in a["parts"]) for a in pool
            if "see" not in a and _anchored(text, a, query, caption, supports)}
    if not docs:
        return EMPTY
    scores = None
    if ranker:
        values = ranker(text, list(docs.values()))
        require(isinstance(values, (list, tuple)) and len(values) == len(docs))
        scores = dict(zip(docs, values, strict=True))
    if caption:
        # Remove IDs, unrelated rows and nonmatching continuations from
        # lexical ranking. A vector cannot decide a tied printed anchor.
        docs = {a["key"]: " ".join(_captions(a, query)) for a in pool if a["key"] in docs}
    hits = fuse(text, docs, scores)
    if not hits:
        return EMPTY
    if caption and len(docs) > 1:
        lexical = fuse(text, docs, None) if scores is not None else hits
        tied = lexical if lexical[0][1] == lexical[1][1] else hits
        keys = sorted(k for k, v in tied if v == tied[0][1])
        if len(keys) > 1:
            kinds = {a["kind"] for a in pool if a["key"] in keys}
            return ("ambiguous", keys) if len(keys) <= 3 and len(kinds) == 1 else EMPTY
    if len(hits) > 1 and hits[0][1] == hits[1][1]:
        return EMPTY
    winner = hits[0][0]
    basis = "hybrid" if scores and scores[winner] >= .79 else "lexical"
    return "candidates", [(winner, basis)]


def _missing_field(text, mentioned, inv):
    field = FIELD.search(text)
    if not field or len(mentioned) != 1 or field[2] != mentioned[0].lower():
        return False
    # Quantities and units have their own check, including written unit aliases.
    requested = set(tokens(field[1]))
    if (inv.chains[mentioned[0]][-1]["kind"] == "table" and
            requested in ({"amperage"}, {"wattage"}, {"mass"}, {"torque"})):
        return False
    if requested & {"count", "quantity", "number", "qty", "current", "reading", "voltage",
                   "temperature", "pressure", "price", "weight", "length"}:
        return False
    return not any(requested <= set(tokens(p["quote"])) for a in inv.chains[mentioned[0]]
                   for p in a["parts"])


def resolve(text, inv, ranker, supports, codes, *, detail_text=None):
    """Return None to retain the direct, facet or explicit redirect route."""
    pool = inv.pool(text, set())
    comparison = _comparison(text, pool)
    if comparison is not None:
        return comparison
    if re.search(r"\b(?:and|or|versus|vs)\b|&", text) and not re.search(r"\bbetween .+ and .+", text):
        return None
    if re.search(r"\b(?:points?|refers?|references?|leads?|links?|sends?)\b", text):
        return None
    terms = _terms(text, pool)
    if terms is not None:
        return terms
    mentioned = inv.mentions(text)
    if _missing_field(detail_text or text, mentioned, inv):
        return EMPTY
    caption = bool(CAPTION.search(text))
    if codes:
        if len(codes) != 1:
            return None
        target = inv.by_lower[codes[0]]
        if target not in pool:
            return EMPTY
        pool = [target]
    measure = (MEASURE.search(text) or COUNTED.search(text) or METRIC.search(text)
               or THRESHOLD.search(text) or DIMENSION.search(text))
    if not measure and (codes or re.search(
            r"\b(?:current|amperage|rated|rating|voltage|wattage|pressure|torque)\b", text)):
        return None
    # A literal used as the subject of a description is not necessarily
    # the requested source. Preserve dedicated lookup and alias behavior.
    details = set(tokens(text)) - set(tokens(" ".join(mentioned)))
    description = (re.search(r"\bbetween .+ and .+", text) or text.endswith(" called")
                   or (re.match(r"(?:what|which) ", text) and mentioned and len(details) >= 2))
    if not (caption or description or measure):
        return None
    if len(mentioned) > 1 and not measure:
        return EMPTY
    if mentioned:
        # Restrict to material actually mentioning each subject.
        pool = [a for a in pool if all(any(re.search(r"\b" + re.escape(k) + r"\b", p["quote"], re.I)
                                           for p in a["parts"]) for k in mentioned)]
    if detail_text is not None:
        if caption:
            text = NAV_VERB.sub("", detail_text)
        elif codes and inv.by_lower[codes[0]]["kind"] == "table":
            text = detail_text
    return _passage(text, pool, ranker, supports, caption)
