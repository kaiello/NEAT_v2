"""R21/R22. English retrieval over an already authorized evidence inventory."""
from collections import defaultdict
import math
import re

from . import intent
from .core import require


LIMIT = 3
EMPTY = ("abstained", [])
BLOCK = re.compile(
    r"\b(?:why|interpret|explain|meaning|mean|describe|infer|predict|estimate|crop|panel|"
    r"zoom|enlarge|neither|nor|never)\b|\bhow\s+(?!(?:many|long|deep|small|wide|high|heavy|tall|thick|far)\b)")
NEGATION = re.compile(r"\b(?:not|rather than|instead of|excluding|except|without)\b")
JOIN = re.compile(r"\s*(?:\band\b|\bversus\b|\bvs\.?(?=\s)|&)\s*")
REVERSE = re.compile(r"\b(?:referenced|cited|linked) by\b")
REDIRECT = re.compile(r"\b(?:point|refer|reference|link|send|lead)s?\b")
DOCUMENT = re.compile(r"\b(from|in|within|to|into|of(?= the )) (?=(?:the )?([a-z0-9-]+)\b)")
ENTRY_NOUN = r"(?: (?:entry|note|term|definition|instruction))?"
SOFT_CLAUSE = re.compile(r"please|thanks|thank you|including (?:its |the )?(?:continuation|continued)")
MISSING_SUFFIX = re.compile(r"\bwithout (?:a |an |the )?(?:letter|suffix|character|ending)\b")
PAGE_HOST = re.compile(r"\bwhich pages? " + intent.HOST_VERB + r"\b")
CODE = re.compile(r"(?<!\w)[a-z]+\d+[a-z0-9_()/-]*")
MODALITY_TYPES = {
    "figure": "figure figures fig figs illustration illustrations drawing drawings diagram diagrams schematic schematics",
    "image": "image images img picture pictures photo photos graphic graphics",
    "table": "table tables chart charts schedule schedules",
    "definition": "definition definitions glossary",
    "text": "text passage passages",
}
MODES = {word: kind for kind, words in MODALITY_TYPES.items() for word in words.split()}
# Content weighting only. Named entities may occur anywhere in a sentence.
FUNCTION = set("""
a an the is was are were of by to from in on at with for and or be it its this that
i me my you can could does do did should what which where who how many when does
show shows find please about called
""".split())
STATES = {"upstream": "before", "ahead": "before", "downstream": "after", "behind": "after",
          "shut": "closed", "bolted": "closed", "unlatched": "open", "stationary": "rest",
          "lamp": "light", "beacon": "light"}


def words(text):
    return set(re.findall("[a-z0-9]+", text.lower()))


def concepts(text):
    text = re.sub(r"^(?:(?:could|would|can) you )?(?:please )?look up\b", " ", text)
    tokens = words(text.replace("spread out", "open")) - FUNCTION - MODES.keys()
    return {STATES.get(t, t) for t in tokens}


def normalize(text):
    lower = " ".join(text.lower().replace("’", "'").split())
    return re.sub(r"([a-z0-9]+)'s\b", r"\1", lower)


def literal(text, key):
    return re.search(r"(?<![\w(-])" + re.escape(key) + r"(?![\w()-])", text)


def quote(a):
    return " ".join(p["quote"] for p in a["parts"])


def plural(noun):
    return noun[:-1] + "ies" if noun.endswith("y") else noun + "s"


class Inventory:
    """Mirror the sealed projection for scoring. Search verifies the real paths separately."""
    def __init__(self, assets, owners=frozenset()):
        self.owners = owners
        self.assets = assets
        self.by_key = {a["key"]: a for a in assets}
        self.by_lower = {k.lower(): a for k, a in self.by_key.items()}
        self.docs = {a["document"].lower() for a in assets if "document" in a}
        self.chains = {}
        self.prefix = defaultdict(list)
        groups = defaultdict(dict)
        for key, asset in self.by_lower.items():
            pair = key.split()
            if 2 <= len(pair) <= 4 and all(t.isalpha() for t in pair):
                groups[" ".join(pair[1:])][pair[0]] = asset
            match = re.fullmatch(r"([a-z]+\d+)(?:[a-z]|\([a-z0-9]+\))", key)
            if match:
                self.prefix[match[1]].append(asset["key"])
            chain = [asset]
            while "see" in chain[-1]:
                target = self.by_key.get(chain[-1]["see"])
                require(target and target not in chain and len(chain) < 3)
                chain.append(target)
            self.chains[asset["key"]] = chain
        self.families = {n: group for n, group in groups.items() if len(group) >= 2}

    def mentions(self, text):
        # An embedded shorter word must not override a longer literal name.
        spans = []
        for name in sorted(self.by_lower, key=len, reverse=True):
            match = literal(text, name)
            if match and not any(lo < match.end() and match.start() < hi for lo, hi, _ in spans):
                spans.append((*match.span(), self.by_lower[name]["key"]))
        return [key for _, _, key in sorted(spans)]

    def family(self, text):
        # Match the whole shared suffix, never just the last noun of a compound.
        return [(n, self.families[n]) for n in sorted(self.families, key=lambda n: (-len(n), n))
                if any(literal(text, form) for form in (n, n + "s", plural(n)))]

    def pool(self, text, shared):
        # A direction belongs to a particular endpoint. A scoped document
        # name such as "drawings" isn't itself an asset type restriction.
        sources, destinations, frames = set(), set(), set()
        sources.update(doc for doc in self.owners & self.docs if literal(text, doc))
        modalities = text
        for match in DOCUMENT.finditer(text):
            direction, slug = match.groups()
            if slug not in self.docs:
                continue
            before = text[:match.start()].rstrip()
            if direction in ("in", "within") and not before and "," in text:
                frames.add(slug)
            elif direction == "from" or (direction in ("in", "within") and any(
                    re.search(r"(?<![\w(-])" + re.escape(k) + ENTRY_NOUN + r"$", before)
                    for k in self.by_lower)):
                sources.add(slug)
                # A source appositive is not a request for a definition
                # at the endpoint. "Reference" remains a redirect verb.
                if before.endswith(" definition"):
                    modalities = modalities.replace(before, before.removesuffix(" definition"), 1)
            else:
                destinations.add(slug)
        if any(len(group) > 1 for group in (sources, destinations, frames)):
            return []
        tokens = words(modalities) - sources - destinations - frames
        # Context like "the glossary sends me to" identifies the source.
        types = {MODES[t] for t in tokens & MODES.keys()} | shared
        if REDIRECT.search(text) and "glossary" in tokens:
            types.discard("definition")
        if len(types) > 1:
            return []
        destination = REDIRECT.search(text) or REVERSE.search(text) or destinations
        pool = []
        for a in self.assets:
            node = self.chains[a["key"]][-1] if destination else a
            if types and node["kind"] not in types:
                continue
            if sources and a.get("document") not in sources:
                continue
            if destinations and node.get("document") not in destinations:
                continue
            if frames and not frames & {a.get("document"), self.chains[a["key"]][-1].get("document")}:
                continue
            pool.append(a)
        return pool


NUMBER = r"(?<![\w.])(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b"
TIME_UNITS = (r"s|secs?|seconds?", r"ms|milliseconds?", r"mins?|minutes?",
              r"hr|hrs|hours?", r"days?", r"cycles?")
TIME = "(?:" + "|".join(TIME_UNITS) + ")"
SCALES = {"celsius": r"°\s*c|degrees? (?:celsius|c)|celsius",
          "fahrenheit": r"°\s*f|degrees? (?:fahrenheit|f)|fahrenheit", "kelvin": "kelvin"}
LENGTH = r"mm|cm|m|km|inches|inch|feet|ft|(?:milli|centi|kilo)?met(?:re|er)s?"
AMPS = r"(?:milli)?(?:amps?|amperes?)"
UNITS = {
    "pressure": r"pa|kpa|mpa|bars?|psi|(?:kilo|mega)?pascals?",
    "temperature": "|".join(SCALES.values()),
    "torque": r"n[ .·-]?m|newton[ -]met(?:re|er)s?",
    "voltage": r"mv|v|kv|(?:milli|kilo)?volts?", "current": "ma|a|" + AMPS,
    "wattage": r"mw|w|kw|(?:milli|kilo)?watts?",
    "weight|mass": r"mg|g|kg|lb|lbs|ounces?|(?:kilo|milli)?grams?",
    "length|width|height|diameter|depth|distance|thickness": LENGTH,
    "cost|price|fee": r"usd|dollars?|euros?|cents?",
}
# Spelled units name a dimension too. Avoid interpreting isolated letters
# and words like "bar" as requests for measurements outside a unit phrase.
DIMENSION = {
    "pressure": r"pressure|psi|kpa|mpa|(?:kilo|mega)?pascals?",
    "temperature": r"temperature|celsius|fahrenheit|kelvin",
    "voltage": r"voltage|(?:milli|kilo)?volts?",
    "wattage": r"wattage|(?:milli|kilo)?watts?",
}


COUNT_INTENT = re.compile(r"\b(?:how many|quantity|qty|count|number)\b")
COUNT_SUBJECT = re.compile(
    r"(?:\bhow many(?: of)?|\b(?:count|quantity|qty|number)(?: (?:is|are))?"
    r"(?: (?:[a-z]+ed|given|shown))? (?:of|for)"
    r"|\bcount(?! (?:in|from|on|with|per|is|are|for|of)\b)) (.+?)"
    r"(?= (?:are|is|do|does|in|of|come|for|on|with|per|from|listed|and)\b|[.?!,;]|$)"
)
COLLECTIVE = {"each", "every", "item", "part", "piece", "unit", "component"}
DETERMINERS = {"total", "overall", "exact", "the", "a", "an", "these", "those", "all", "each", "every"}
# "2 a day" isn't a current rating. Preserve case in the original evidence.
CURRENT = r"mA|A|(?i:" + AMPS + r")"


def singular(word):
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(("ches", "shes", "xes", "zes", "sses")):
        return word[:-2]
    return word[:-1] if word.endswith("s") and not word.endswith(("ss", "us", "is")) else word


def count_subjects(text, chain):
    phrases = [m[1] for m in COUNT_SUBJECT.finditer(text)]
    # Pre-nominal forms ("large cotter pin count") retain every modifier.
    for m in re.finditer(r"\b(?:count|qty|quantity|number)\b", text):
        head = []
        for token in reversed(re.findall(r"[a-z0-9-]+|[.,;?!]", text[:m.start()])):
            if token in FUNCTION or token in {"list", "give", "tell", "get", "report"} or token in ".,;?!":
                break
            head.append(token)
        if head:
            phrases.append(" ".join(reversed(head)))
    for phrase in phrases:
        # A table ID or complete lookup key names the scope of the count.
        # Never discard individual words just because a key shares them.
        subject = re.sub(r"^(?:the|a|an) ", "", phrase)
        if any(subject == a["key"].lower() for a in chain):
            continue
        subject = re.sub(r"\btable (?=[a-z]+\d)", "", subject)
        tokens = words(CODE.sub("", subject)) - DETERMINERS
        if tokens:
            yield {singular(w) for w in tokens}


def count_support(text, chain):
    rows = []
    for asset in chain:
        for part in asset["parts"]:
            for line in part["quote"].lower().splitlines():
                line = CODE.sub("", line)
                if re.search(NUMBER, line):
                    rows.append(({singular(w) for w in words(line)}, asset["kind"]))
    groups = intent.group_labels(text)
    if groups:
        labels = {w for g in groups for w in g.split()}
        rows = [(row, kind) for row, kind in rows if labels <= row]
    # An unspecified or collective count still needs a numbered table.
    for subject in list(count_subjects(text, chain)) or [set()]:
        if subject <= COLLECTIVE:
            if not any(kind == "table" for _, kind in rows):
                return False
        elif not any(subject <= row for row, _ in rows):
            return False
    return True


def electrical(text):
    # Temporal qualifiers do not imply amperage. Keep an independent
    # electrical request even if the same question mentions an edition.
    stripped = re.sub(r"\b(?:still|remains?|up to date and) current\b"
                      r"|\bcurrent (?:edition|revision|version|issue|release|copy)\b", " ", text)
    stripped = re.sub(r"\b(?:the|this|show|list|find) current "
                      r"(?!(?:rating|value|limit|level|flow|draw|drawn|supplied|delivered|requirement|"
                      r"for|of|in|is|does|at|on|through)\b)"
                      r"(?=[a-z0-9])", " ", stripped)
    return re.search(r"\b(?:current|amperage|" + AMPS + r")\b|\bin ma\b|\bin a$", stripped)


# A requested unit is verified against the original row by _supports.
# Do not also require its spelled-out form when the row uses a symbol.
IN_UNITS = "|".join([TIME, *(v for k, v in UNITS.items() if k != "current"), "ma|" + AMPS])
UNIT_REQUEST = re.compile(r"\b(?:how many|in) (?:" + IN_UNITS + r")\b|\bin a$")
ROW_FIELDS = {"voltage", "wattage", "pressure", "temperature", "torque", "weight", "mass"}


def _requested(text, attr, units):
    if attr == "current":
        return electrical(text)
    return re.search(r"\b(?:" + DIMENSION.get(attr, attr) + r")\b"
                     r"|\bin (?:" + units + r")\b", text)


def _measured(text):
    return (intent.METRIC.search(text) or intent.MEASURE.search(text) or intent.THRESHOLD.search(text)
            or re.search(r"\b(?:duration|elapsed time|how long)\b", text) or UNIT_REQUEST.search(text)
            or any(_requested(text, attr, units) for attr, units in UNITS.items()))


def supports(text, chain):
    """Require compatible dimensions on the selected evidence, not elsewhere."""
    if chain[-1]["kind"] == "table" and _measured(text):
        fields = ROW_FIELDS | {"current", "amperage"} if electrical(text) else ROW_FIELDS
        return intent.table_evidence(text, chain, _supports, UNIT_REQUEST, fields)
    return _supports(text, chain)


def _supports(text, chain):
    original = "\n".join(p["quote"] for a in chain for p in a["parts"])
    body = original.lower()

    def measured(units):
        prefix = NUMBER.removesuffix(r"\b")
        if units == UNITS["current"]:
            return re.search(r"(?i:" + prefix + r")[ \t]*(?:" + CURRENT + r")\b", original)
        return re.search(prefix + r"[ \t]*(?:" + units + r")\b", body)

    if re.search(r"\bwhen (?:is|does|do|will|did)\b", text):
        if not re.search(r"\b(?:\d{1,2}:\d{2}|\d{4}-\d{2}-\d{2}|(?:mon|tues|wednes|thurs|fri|satur|sun)day"
                         r"|january|february|march|april|may \d{1,2}|june|july|august|september|october|november|december)\b"
                         r"|\bschedule[^.\n]*\b\d+\b", body):
            return False
    # A count of cycles is not an elapsed time. A request naming a unit
    # must not fall back to an arbitrary count (including a figure ID).
    explicit = False
    for units in (*TIME_UNITS, *UNITS.values()):
        if units in TIME_UNITS and re.search(r"\bin (?:" + units + r")\b", text) and not measured(units):
            return False
        if re.search(r"\bhow many (?:" + units + r")\b", text):
            explicit = True
            if not measured(units):
                return False
    duration = (re.search(r"\bhow many " + TIME + r"\b", text)
                or re.search(r"\bhow long\b.*\b(?:takes?|wait|before|after|cycle|delay|lasts?|"
                             r"interval|hold|period|pause|timeout|session|phase|shift)\b", text)
                or re.search(r"\b(?:duration|elapsed time)\b", text))
    if duration and not measured(TIME):
        return False
    if not duration and "how long" in text and not measured(LENGTH):
        return False
    # Do not satisfy an explicit scale with a different one or a bare angle.
    for scale, forms in SCALES.items():
        if re.search(r"\b" + scale + r"\b", text) and not measured(forms):
            return False
    for attr, units in UNITS.items():
        if _requested(text, attr, units) and not measured(units):
            if attr != "cost|price|fee" or not re.search(r"[$€]\s*\d+", body):
                return False
    dimension = intent.MEASURE.search(text)
    if dimension and not measured(UNITS["weight|mass"] if dimension[1] == "heavy" else LENGTH):
        return False
    counted = intent.count_object(text, body.splitlines())
    if counted is not None:
        return counted
    if text.endswith(" called") and re.search(r"\ba count of\b", text):
        return "count" in words(body)
    if not duration and not explicit and COUNT_INTENT.search(text):
        return count_support(text, chain)
    return True


def ranked(text, pool, inventory, ranker):
    normalized = PAGE_HOST.sub("which", text)
    tokens = concepts(normalized)
    if not tokens or not pool:
        return []
    quotes = [quote(a) for a in pool]
    scores = ranker(text, quotes) if ranker else [0.] * len(pool)
    # "in volts" can be printed as "V". Rank the named table subject,
    # then require the unit on that subject's row in supports().
    table_tokens = concepts(UNIT_REQUEST.sub(" ", normalized)) or tokens
    require(isinstance(scores, (list, tuple)) and len(scores) == len(pool)
            and all(type(s) in (int, float) and math.isfinite(s) and -1 <= s <= 1 for s in scores))
    # An explicit noun can match both an inventory head and the printed
    # wording. Limit this second lexical anchor to a unique, specific head.
    # Every competitor still participates in the semantic margin.
    head = re.search(r"\b(?:which|what) ([a-z]+)\b", text)
    named = []
    if head and head[1] not in FUNCTION and singular(head[1]) not in COLLECTIVE:
        named = [a["key"] for a in pool if a["key"].lower().split()[-1] == head[1]]
    lexical, hybrid = [], []
    for a, q, score in zip(pool, quotes, scores):
        key = a["key"]
        terms = table_tokens if a["kind"] == "table" else tokens
        content = concepts(q.lower())
        if a["kind"] in ("figure", "image"):
            terms = {singular(t) for t in terms}
            content = {singular(t) for t in content}
        overlap = len(terms & content)
        if overlap == len(terms) or (overlap >= 2 and overlap * 3 >= len(terms) * 2):
            lexical.append((-overlap, -score, key, "hybrid" if score >= .8 else "lexical"))
        if head and named == [key] and head[1] in words(q):
            overlap += 1
        bonus = .025 * min(overlap, 2) if score >= .79 else 0.
        hybrid.append((-(score + bonus), key, "hybrid" if overlap else "semantic"))
    if lexical:
        best = min(lexical)[0]
        return [(key, basis) for count, _, key, basis in sorted(lexical) if count == best]
    hybrid.sort()
    value, key, basis = hybrid[0]
    terminal = inventory.chains[key][-1]["key"]
    runner = next((v for v, k, _ in hybrid[1:] if inventory.chains[k][-1]["key"] != terminal), None)
    collection = inventory.by_key[key]["kind"] == "table" and re.search(r"\b(?:list|inventory|collection)\b", text)
    if ((len(tokens) >= 2 or collection) and -value >= .8
            and (runner is None or runner - value >= .03)):
        return [(key, basis)]
    return []


def unique_cue(tokens, family):
    owners = {a["key"]: {singular(t) for t in concepts(quote(a).lower())} for a in family}
    keys = set()
    for token in {singular(t) for t in tokens}:
        have = [k for k, content in owners.items() if token in content]
        if len(have) == 1:
            keys.add(have[0])
    return next(iter(keys)) if len(keys) == 1 else None


def contrast(text, inv, marker):
    positive = text[:marker.start()].strip(" ,")
    negative = re.split(r"[.?!;]|\b(?:what|which|where|how)\b", text[marker.end():], 1)[0].strip()
    tail = text[marker.end():].strip()[len(negative):]
    if inv.mentions(tail) or CODE.search(tail):
        return EMPTY
    if not positive or not negative or JOIN.search(positive) or JOIN.search(negative):
        return EMPTY
    pool = inv.pool(positive, set())
    left, right = inv.mentions(positive), inv.mentions(negative)
    if len(left) > 1 or len(right) > 1:
        return EMPTY
    a, b = next(iter(left), None), next(iter(right), None)
    for _, group in inv.family(positive + " " + negative):
        pos, neg = (words(side) & group.keys() for side in (positive, negative))
        if len(pos) != 1 or len(neg) != 1:
            return EMPTY
        a, b = (group[next(iter(mods))]["key"] for mods in (pos, neg))
    if not a or not b:
        # Both descriptions must supply distinct, inventory-backed cues.
        # A bare exclusion cannot manufacture its opposite.
        items = [item for item in pool if "see" not in item]
        b = b or unique_cue(concepts(negative), items)
        if not b:
            return EMPTY
        items = [item for item in items if item["kind"] == inv.by_key[b]["kind"]]
        a = a or unique_cue(concepts(positive), items)
    if not a or not b or a == b:
        return EMPTY
    first, second = inv.by_key[a], inv.by_key[b]
    if (first not in pool or second not in inv.pool(negative, set())
            or first["kind"] != second["kind"] or "see" in first or "see" in second):
        return EMPTY
    # A scoped exclusion cannot discard a second request about a visual.
    if first["kind"] in ("image", "figure", "table") and tail.strip(" .,?!;"):
        return EMPTY
    for part, asset in ((positive, first), (negative, second)):
        if CODE.search(part) and asset["kind"] in ("figure", "image"):
            if not intent.visual_match(part, [asset], MODES.keys(), inv.docs):
                return EMPTY
    if not _explicit_detail(_unframe(positive, inv.docs), inv.chains[a], inv.owners):
        return EMPTY
    if not supports(text, inv.chains[a]):
        return EMPTY
    return ("sources", [(a, "reference")]) if left else ("candidates", [(a, "lexical")])


def component(text, pool, inv, owners):
    for noun, group in inv.family(text):
        # A complete table title containing the component (e.g. "door
        # parts") is a compound name, not a bare request for a sibling.
        for asset in pool:
            if asset["kind"] == "table":
                title = asset["parts"][0]["quote"].partition(":")[2].split(".")[0].strip().lower()
                if literal(title, noun) and len(words(title)) > 1 and literal(text, title):
                    return None
        modifiers = words(text) & group.keys()
        members = [a for a in group.values() if a in pool]
        feature = re.search(r"\b(?:made (?:of|from)|have|include|contain) (.+)$", text)
        if feature:
            wanted = set(intent.tokens(feature[1]))
            members = [a for a in members if wanted and any(
                wanted <= set(intent.tokens(p["quote"])) for p in a["parts"])]
            if not members:
                return EMPTY
        if len(modifiers) == 1:
            asset = group[next(iter(modifiers))]
            if asset in members:
                return "candidates", [(asset["key"], "lexical")]
            return EMPTY
        if modifiers:
            return EMPTY
        # Retain a possessive owner as context. Reject unknown adjectival
        # lookups rather than reassigning them to some existing sibling.
        adjacent = re.search(r"\b(?:the|a|show|find) ([a-z]+) " + noun + r"s?\b", text)
        key = unique_cue(concepts(text), members)
        if adjacent and adjacent[1] not in owners | FUNCTION | {"current"}:
            # A descriptive adjective must itself identify the sibling.
            if not key or key != unique_cue({adjacent[1]}, members):
                return EMPTY
        if key:
            return "candidates", [(key, "lexical")]
        if not all(supports(text, inv.chains[a["key"]]) for a in members):
            return EMPTY
        choices = sorted(a["key"] for a in members)
        return ("ambiguous", choices) if 2 <= len(choices) <= LIMIT else EMPTY
    return None


def clauses(text, inv):
    # Literal comma lists have two or three members. Retain punctuation
    # after a completed comparison as part of the clause.
    text = re.sub(r",\s+and\b", " and", text)
    if "," in text and not JOIN.search(text.partition(",")[0]):
        pieces = re.split(r"\s*,\s*|\s+and\s+", text)
        if all(len(inv.mentions(p)) == 1 for p in pieces):
            return pieces, True
        if any(CODE.search(p) for p in pieces):
            # Preserve the whole clause for modifier and continuation checks.
            targets = [p for p in pieces if CODE.search(p) or inv.mentions(p)]
            if (len(targets) != 1 or JOIN.search(text)
                    or any(not SOFT_CLAUSE.fullmatch(p) for p in pieces if p not in targets)):
                return [], True
    parts = JOIN.split(text)
    strict = bool(re.search(r"\b(?:compare|versus|vs|between)\b", text))
    if len(parts) > LIMIT or any(not p.strip(" ,") for p in parts):
        return [], strict
    if len(parts) == 2:
        for noun, group in inv.family(parts[1]):
            if not literal(parts[0], noun) and words(parts[0]) & group.keys() and words(parts[1]) & group.keys():
                return [re.sub(r"\b(?:" + plural(noun) + "|" + noun + r"s)\b", noun, p)
                        for p in (parts[0] + " " + noun, parts[1])], True
    merged = [parts[0]]
    for part in parts[1:]:
        independent = inv.mentions(part) or CODE.search(part) or (words(part) & MODES.keys())
        continuation = re.search(r"\b(?:its|their|each|it|they|continues?|should the|whether)\b", part)
        if not strict and not independent and (continuation or not concepts(part)):
            merged[-1] += " and " + part
        else:
            merged.append(part)
    return merged, strict


def _unframe(text, docs):
    # Eligibility is checked on the original clause. Only remove locations
    # already recognized by Inventory.pool, never arbitrary prepositions.
    spans = []
    for m in DOCUMENT.finditer(text):
        if m[2] in docs and not text[:m.start()].endswith("made "):
            spans.append((m.start(), m.end(2)))
    for start, end in reversed(spans):
        text = text[:start] + " " + text[end:]
    return " ".join(text.strip(" ,").split())


DETAIL_META = {"current", "original", "printed", "both", "entry", "note", "term",
               "instruction", "passage", "item"}


def _explicit_detail(text, chain, owners=frozenset()):
    """A named feature or material must occur on one printed evidence line."""
    key = chain[0]["key"].lower()
    name = re.escape(key)
    # A first-person task in its own sentence is not an adjective on
    # the next command. Keep the complete question for scope and units.
    lead = re.match(r"(?:i|we) (?:need|want|have) to [^.!?]+\.\s+", text)
    if lead and not literal(lead[0], key) and literal(text[lead.end():], key):
        text = text[lead.end():]
    for owner in sorted(owners):
        text = re.sub(r"\b" + re.escape(owner) + r" (?=" + name + r"\b)", "", text)
    subject = r"(?:the )?(?P<mod>.*?)(?<![\w(-])" + name
    feature = re.fullmatch(r"(?:does|do) " + subject
                           + r" (?:have|include|contain|hold|carry|provide|use) (?:any )?(.+)", text)
    material = re.fullmatch(r"(?:is|are) " + subject + r" made (?:of|from) (.+)", text)
    contents = re.fullmatch(r"(?:are|is) there (?:any )?(.+) in (?:the )?(?:table )?" + name, text)
    detail = feature or material or contents
    if detail:
        if contents:
            required = set(intent.tokens(contents[1]))
        else:
            required = set(intent.tokens(detail[2]))
            required |= set(intent.tokens(detail["mod"])) - DETAIL_META
    elif chain[-1]["kind"] == "table":
        # Unit and count requests already bind their subjects on a row.
        # Navigation is validated separately by visual_match.
        if (intent.PAGE.search(text) or _measured(text) or COUNT_INTENT.search(text)
                or REDIRECT.search(text) or REVERSE.search(text)):
            return True
        return intent.table_fields(text, chain)
    elif chain[0]["kind"] in ("definition", "text"):
        if re.match(r"(?:is|are|does|do) (?:the )?" + name + r" (?:in|from|within) ", text):
            return False
        command = intent.NAV_VERB.match(text)
        # Page and caption descriptors are validated against the visual
        # asset, never against the literal glossary term in the command.
        if not command or intent.PAGE.search(text) or REVERSE.search(text) or (
                len(chain) > 1 and chain[-1]["kind"] in ("figure", "image") and REDIRECT.search(text)):
            return True
        request = re.sub(r" in the current (?:edition|revision)$", "", text[command.end():])
        match = literal(request, key)
        if not match:
            return False
        before = request[:match.start()]
        after = request[match.end():].strip(" ,")
        after = re.sub(r"^(?:made (?:of|from)|with)\b", "", after)
        required = (set(intent.tokens(before)) - owners) | set(intent.tokens(after))
        required -= DETAIL_META
        if not required:
            return True
    else:
        return True
    return bool(required) and any(required <= set(intent.tokens(line))
                                  for a in chain for p in a["parts"] for line in p["quote"].splitlines())


def _descriptors(text, docs):
    return {singular(t) for t in concepts(intent.NAV_VERB.sub("", _unframe(text, docs)))}


def _caption_detail(text, asset, docs):
    """A request for a specific view must not combine details across captions."""
    if asset["kind"] not in ("figure", "image") or not intent.NAV_VERB.match(text):
        return True
    if not (words(text) & MODES.keys()) or JOIN.search(text):
        return True
    wanted = _descriptors(text, docs)
    return any(wanted <= {singular(t) for t in concepts(p["quote"].lower())}
               for p in asset["parts"])


def _clarify(text, hits, inv):
    # A lexical tie is not a list request. A partial token overlap may
    # hide a missing qualifier, so require complete descriptive coverage.
    keys = sorted(key for key, _ in hits)
    if not 2 <= len(keys) <= LIMIT or len({inv.by_key[k]["kind"] for k in keys}) != 1:
        return EMPTY
    wanted = _descriptors(text, inv.docs)
    if not wanted or not all(any(wanted <= {singular(t) for t in concepts(p["quote"].lower())}
                                 for p in inv.by_key[k]["parts"])
                             and supports(text, inv.chains[k]) for k in keys):
        return EMPTY
    return "ambiguous", keys


def select(question, assets, ranker, *, trace=None):
    """Plan the bounded request, then score only eligible pools. Emit no prose."""
    text = normalize(question).rstrip(".?!")
    if trace is not None:
        trace.update(inventory=len(assets), route="policy")
    if not assets:
        return EMPTY
    owners = set(re.findall(r"([a-z0-9-]+)['’]s\b", question.lower()))
    inv = Inventory(assets, owners)
    # Normalize an explicit two-ID list without removing "both pages"
    # from a continuation request. Unknown IDs still fail validation.
    pair = re.fullmatch(r"((?:show|find|open|compare) )both (" + CODE.pattern
                        + r" and " + CODE.pattern + r")", text)
    if pair:
        if len(set(pair[2].split(" and "))) != 2:
            return EMPTY
        text = pair[1] + pair[2]
    if "mean" in text:
        # Strip a recognized outer scope only for parsing the definition.
        # The original request still determines document eligibility.
        scoped = text
        for doc in sorted(inv.docs):
            location = r"(?:in|within|from) (?:the )?" + re.escape(doc)
            scoped = re.sub(r"^" + location + r",\s*|\s+" + location + r"(?=\s+mean$|$)", "", scoped)
        meaning = intent.MEANING.fullmatch(scoped)
        if meaning:
            subject = meaning[1].strip("\"'")
            term = inv.by_lower.get(subject)
            pool = inv.pool(text, set())
            if term:
                if term in pool and all(a["kind"] == "definition" for a in inv.chains[term["key"]]):
                    return "sources", [(term["key"], "reference")]
                return EMPTY
            siblings = inv.families.get(subject, {})
            keys = sorted(a["key"] for a in siblings.values() if a in pool)
            if 2 <= len(keys) <= LIMIT and all(
                    a["kind"] == "definition" for k in keys for a in inv.chains[k]):
                return "ambiguous", keys
            return EMPTY
    if BLOCK.search(text):
        return EMPTY
    spans = list(CODE.finditer(text))
    codes = [m[0] for m in spans]
    if any(m.start() and text[m.start()-1] in "-/(" for m in spans):
        return EMPTY
    if intent.VISUAL_QUESTION.search(text) and (codes or words(text) & MODES.keys()):
        table = inv.by_lower.get(codes[0]) if len(codes) == 1 else None
        if (not table or table["kind"] != "table"
                or intent.VISUAL_QUESTION.search(intent.table_question(_unframe(text, inv.docs), table))):
            return EMPTY
    unknown = [c for c in codes if c not in inv.by_lower]
    if unknown:
        field = re.search(r"\bwhat (?:is the )?([a-z]+)", text)
        if (field and field[1] not in MODES and not intent.PAGE.fullmatch(field[1])
                and field[1] not in ("is", "are", "does")):
            return EMPTY
        if (len(codes) == 1 and literal(text, codes[0])
                and not NEGATION.search(MISSING_SUFFIX.sub("", text))
                and not inv.mentions(text)):
            names = sorted(k for k in inv.prefix[codes[0]] if inv.by_key[k] in inv.pool(text, set()))
            if 2 <= len(names) <= LIMIT:
                return "ambiguous", names
        return EMPTY
    for split in re.finditer(r"\bor\b", text):
        sides = text[:split.start()], text[split.end():]
        first, second = (set(inv.mentions(side)) for side in sides)
        if first and second and first != second:
            return EMPTY
        for _, family in inv.family(text):
            a, b = (words(side) & family.keys() for side in sides)
            if a and b and a != b:
                return EMPTY
    markers = list(NEGATION.finditer(text))
    if markers:
        return contrast(text, inv, markers[0]) if len(markers) == 1 else EMPTY
    # A printed ID is resolved per clause, including on comparisons and lists.
    # Do not let an early contextual lookup bypass the per-asset detail check.
    visual = any(inv.by_lower[c]["kind"] in ("figure", "image") for c in codes)
    linked = any(len(inv.chains[k]) > 1 and inv.chains[k][-1]["kind"] in ("figure", "image", "table")
                 for k in inv.mentions(text))
    page_lookup = (codes or linked) and intent.PAGE.search(text)
    navigation = bool(visual or page_lookup or REVERSE.search(text) or (linked and REDIRECT.search(text)))
    if navigation:
        if len(codes) > 1 and intent.PAIR.search(text):
            return EMPTY
        text = intent.page_request(text)
    if trace is not None:
        trace.update(route="navigation" if navigation else "context")
    mentioned = inv.mentions(text)
    if len(mentioned) == 1:
        key = mentioned[0]
        if not _explicit_detail(_unframe(text, inv.docs), inv.chains[key], owners):
            return EMPTY
        # Preserve the possessive distinction lost by general normalization.
        possessive = re.fullmatch(r"(?:what|which) (?:is |are )?(?:the )?"
                                  + re.escape(key.lower()) + r"'s (.+)",
                                  " ".join(question.lower().replace("’", "'").split()).rstrip(".?!"))
        if possessive and not navigation:
            text = "what is the " + possessive[1] + " of " + key.lower()
    contextual = None if navigation else intent.resolve(
        text, inv, ranker, supports, codes, detail_text=_unframe(text, inv.docs))
    if contextual is not None:
        if trace is not None:
            trace["eligible"] = [len(inv.pool(text, set()))]
        return contextual
    # A leading document frame is shared context, not a comma-list item.
    prefix, comma, rest = text.partition(",")
    frame = DOCUMENT.match(prefix)
    if comma and frame and frame[2] in inv.docs and not inv.mentions(prefix) and not CODE.search(prefix):
        pieces, strict = clauses(rest.strip(), inv)
        pieces = [prefix + ", " + p for p in pieces]
    else:
        pieces, strict = clauses(text, inv)
    if not 1 <= len(pieces) <= LIMIT:
        return EMPTY
    shared = set()
    if strict or all(inv.mentions(piece) for piece in pieces):
        shared = {MODES[t] for t in words(pieces[0]) & MODES.keys()
                  if t.endswith("s") and t not in inv.docs}
    plans = []
    if trace is not None:
        trace.update(route="navigation" if navigation else "facets", clauses=len(pieces), eligible=[])
    for piece in pieces:
        pool = inv.pool(piece, shared)
        if trace is not None:
            trace["eligible"].append(len(pool))
        literal_keys = inv.mentions(piece)
        if not pool or len(literal_keys) > 1:
            return EMPTY
        if literal_keys:
            key = literal_keys[0]
            if inv.by_key[key] not in pool:
                return EMPTY
            if not _explicit_detail(_unframe(piece, inv.docs), inv.chains[key], owners):
                return EMPTY
            target = inv.chains[key][-1]
            if REVERSE.search(piece) and len(inv.chains[key]) < 2:
                return EMPTY
            if navigation and (target["kind"] in ("figure", "image") or intent.PAGE.search(piece)):
                if not intent.visual_match(piece, inv.chains[key], MODES.keys(), inv.docs):
                    return EMPTY
                piece = re.sub(r"\bpages? numbers?\b", "page", piece)
            if target["kind"] == "table":
                piece = _unframe(piece, inv.docs)
            choices = [(key, "reference")]
        else:
            if navigation:
                return EMPTY
            result = component(piece, pool, inv, owners)
            # An interrogative noun alone is not a verified entity.
            # Keep the complete eligible pool for lexical and E5 scoring.
            if result and result[0] != "candidates":
                return result if len(pieces) == 1 else EMPTY
            choices = result[1] if result else None
        plans.append((piece, pool, choices))
    answers = {}
    for piece, pool, choices in plans:
        hits = choices or ranked(piece, pool, inv, ranker)
        if trace is not None:
            trace.setdefault("selected", []).append(len(hits))
        if not choices and any(not _caption_detail(piece, inv.by_key[key], inv.docs) for key, _ in hits):
            return EMPTY
        if len(hits) > 1 and len(plans) == 1:
            return _clarify(piece, hits, inv)
        if not hits or (len(plans) > 1 and len(hits) != 1):
            return EMPTY
        for key, basis in hits:
            if strict and key in answers:
                return EMPTY
            if not supports(piece, inv.chains[key]):
                return EMPTY
            answers.setdefault(key, basis)
    status = "sources" if all(b == "reference" for b in answers.values()) else "candidates"
    return status, list(answers.items())
