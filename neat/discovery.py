"""R13/R14. Choose bounded retrieval seeds, never generate source assertions."""
import math
import re

from .core import require


LIMIT = 3
FLOOR = 0.80
MARGIN = 0.03
# Only structural words can surround a literal key for a source lookup.
FRAME = frozenset("""
a an the what which where can could would you i me is are do does this that for
of on in to from under by with please find show get open locate look up see list
compare versus and between give point points refer refers reference references link links
term terms definition definitions glossary entry entries text caption captions
figure figures illustration illustrations table tables image images source sources
page pages full original printed manual document called named send sends
""".split())
BLOCK = re.compile(
    r"\b(?:why|interpret|explain|meaning|mean|describe|infer|predict|estimate|"
    r"crop|panel|zoom|enlarge|except|not|without|instead|rather|or|never|"
    r"who|when|cost|price|weight|length|height|width|distance|temperature)\b"
    r"|\bhow\s+(?!many\b)"
)
TYPES = {"table": "table", "figure": "figure", "image": "image", "illustration": "figure",
         "definition": "definition", "text": "text"}
CODE = re.compile(r"(?<!\w)[a-z]+\d+[a-z]*(?:\([a-z0-9]+\))?(?!\w)")


def _words(s):
    return set(re.findall("[a-z0-9]+", s.lower()))


def _content(s):
    return _words(s) - FRAME - {"shows", "listed", "lists", "how", "many", "about", "contains"}


def _reference(clause, assets):
    """Require a literal whole key and a lookup frame, never accept an embedded ID."""
    found = []
    for asset in assets:
        key = asset["key"].lower()
        match = re.search(r"(?<![\w(-])" + re.escape(key) + r"(?![\w()-])", clause)
        if match and _words(clause[:match.start()] + " " + clause[match.end():]) <= FRAME:
            found.append(asset["key"])
    return found


def _rank(clause, assets, ranker):
    tokens = _content(clause)
    if not tokens or not assets:
        return []
    quotes = [" ".join(p["quote"] for p in a["parts"]) for a in assets]
    scores = [0.] * len(assets)
    if ranker:
        scores = ranker(clause, quotes)
        require(len(scores) == len(assets) and all(
            type(s) in (float, int) and math.isfinite(s) and -1 <= s <= 1 for s in scores))
    # Exact content coverage beats a high-scoring distractor. Otherwise retain
    # only the strongest lexical overlap, using cosine as a secondary order.
    ranked = []
    for asset, quote, score in zip(assets, quotes, scores):
        overlap = len(tokens & _words(quote))
        if overlap == len(tokens) or (overlap >= 2 and overlap / len(tokens) >= 2/3):
            basis = "hybrid" if score >= FLOOR else "lexical"
            ranked.append((-overlap, -score, asset["key"], basis))
    if ranked:
        best = min(ranked)[0]
        return [(key, basis) for count, _, key, basis in sorted(ranked) if count == best][:LIMIT]
    # No lexical support. An isolated semantic lead is a related candidate
    # only. Compare against the runner-up before truncation.
    ordered = sorted(zip(scores, (a["key"] for a in assets)), key=lambda x: (-x[0], x[1]))
    first, key = ordered[0]
    if (len(tokens) >= 2 and first >= FLOOR
            and (len(ordered) == 1 or first - ordered[1][0] >= MARGIN)):
        return [(key, "semantic")]
    return []


def _by_kind(clause, assets, shared):
    kinds = {TYPES[w.removesuffix("s")] for w in _words(clause) if w.removesuffix("s") in TYPES}
    kinds |= shared
    if not kinds:
        return assets
    if len(kinds) != 1:
        return []
    if re.search(r"\b(?:point|refer|reference|link)s?\b", clause):
        # A typed destination request can seed only a declared alias. The actual
        # hop and destination must still be read from the authorized graph.
        table = {a["key"]: a for a in assets}
        return [a for a in assets if a.get("see") in table and table[a["see"]]["kind"] in kinds]
    return [a for a in assets if a["kind"] in kinds]


def select(question, assets, ranker):
    """Return seed/basis pairs, or unselected alternatives for ambiguous families."""
    empty = ("abstained", [])
    text = question.lower().strip().rstrip(".?!")
    if BLOCK.search(text):
        return empty
    clauses = re.split(r"\s*(?:\band\b|\bversus\b|\bvs\.?(?=\s)|&)\s*", text)
    if len(clauses) > LIMIT or any(not c.strip(" ,") for c in clauses):
        return empty
    shared = {kind for word, kind in TYPES.items() if word + "s" in _words(clauses[0])}
    plans = []
    # Validate all hard identifiers before invoking either fuzzy lane.
    for clause in clauses:
        clause = clause.strip(" ,")
        pool = _by_kind(clause, assets, shared)
        if not pool:
            return empty
        matched = _reference(clause, pool)
        if len(matched) == 1:
            plans.append((clause, pool, matched[0]))
            continue
        if matched or _reference(clause, assets):
            return empty
        if any(c.isdigit() for c in clause):
            codes = CODE.findall(clause)
            if len(clauses) == len(codes) == 1 and re.fullmatch("[a-z]+[0-9]+", codes[0]):
                family = sorted(a["key"] for a in pool
                                if re.fullmatch(codes[0] + "[a-z]", a["key"].lower()))
                if len(family) > 1:
                    return ("ambiguous", family) if len(family) <= LIMIT else empty
            return empty
        plans.append((clause, pool, None))

    seeds = []
    for clause, pool, key in plans:
        choices = [(key, "reference")] if key else _rank(clause, pool, ranker)
        if not choices or (len(clauses) > 1 and len(choices) != 1):
            return empty
        seeds.extend(choices)
    if len({key for key, _ in seeds}) != len(seeds):
        return empty
    status = "sources" if all(b == "reference" for _, b in seeds) else "candidates"
    return status, seeds
