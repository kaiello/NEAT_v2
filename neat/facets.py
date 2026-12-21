"""R18. Only resolve facets grounded in the active inventory. No generated prose."""
from collections import defaultdict
import re

from . import discovery as base


EMPTY = ("abstained", [])
EXCLUDE = re.compile(r"\s*,\s*not\s+|\s+rather\s+than\s+")
JOIN = re.compile(r"\s*(?:\band\b|\bversus\b|\bvs\.?(?=\s)|&)\s*")


def _literal(text, assets):
    """Unique full reference or unambiguous literal caption, without fuzzy exclusion."""
    pool = base._by_kind(text, assets, set())
    refs = base._reference(text, pool)
    if len(refs) == 1:
        return next(a for a in pool if a["key"] == refs[0]), "reference"
    # Keep adjectives that double as commands (e.g. open). Match an actual
    # contiguous caption phrase rather than subtracting an unwanted result.
    phrase = re.sub(r"^(?:(?:show|find|locate|the|a|an|figure|image) )+", "", text)
    if len(phrase.split()) < 2 or re.search(r"\d", phrase):
        return None
    matches = [a for a in pool if a["kind"] in ("figure", "image")
               and any(re.search(r"\b" + re.escape(phrase) + r"\b", p["quote"].lower())
                       for p in a["parts"])]
    return (matches[0], "lexical") if len(matches) == 1 else None


def _contrast(clauses, assets):
    if len(clauses) != 2 or any(base.BLOCK.search(c) or JOIN.search(c) or "," in c for c in clauses):
        return EMPTY
    wanted, excluded = (_literal(c, assets) for c in clauses)
    if not wanted or not excluded:
        return EMPTY
    target, basis = wanted
    other = excluded[0]
    if (target["key"] == other["key"] or target["kind"] != other["kind"]
            or "see" in target or "see" in other):
        return EMPTY
    status = "sources" if basis == "reference" else "candidates"
    return status, [(target["key"], basis)]


def _families(assets):
    groups = defaultdict(dict)
    for a in assets:
        words = a["key"].lower().split()
        if len(words) == 2 and all(w.isalpha() for w in words):
            groups[words[1]][words[0]] = a
    return {noun: items for noun, items in groups.items() if len(items) > 1}


def _components(text, assets):
    """Complete shared nouns only when every qualifier names a real sibling."""
    families = _families(assets)
    words = base._words(text)
    for noun, family in families.items():
        if not {noun, noun + "s"} & words:
            continue
        pair = re.fullmatch(
            r"(?:(?:compare|show|find|the) )*([a-z]+) and (?:the )?([a-z]+) " + noun + "s?", text)
        if pair:
            left, right = pair.groups()
            if (left not in family or right not in family or left == right
                    or family[left]["kind"] != family[right]["kind"]):
                return EMPTY
            return "sources", [(family[w]["key"], "reference") for w in (left, right)]
        if JOIN.search(text) or "," in text or any(c.isdigit() for c in text):
            continue
        content = base._content(text) - {noun, noun + "s"}
        if not content:
            pool = base._by_kind(text, family.values(), set())
            names = sorted(a["key"] for a in pool)
            return ("ambiguous", names) if 1 < len(names) <= base.LIMIT else EMPTY
        # An unrecognized modifier on an explicit lookup is not permission to
        # substitute a neighboring part, even when E5 has a clear favorite.
        if (not words.intersection(family)
                and re.fullmatch(r"(?:(?:find|show|the|a) )*[a-z]+ " + noun + "s?", text)):
            return EMPTY
    return None


def _inventory(text, assets, ranker):
    # A collection request supplies structure even with one subject token.
    # Preserve the complete competitor set, score validation, floor and margin.
    scores = []

    def capture(term, quotes):
        scores.extend(ranker(term, quotes))
        return scores

    result = base.select(text, assets, capture)
    if result != EMPTY or len(scores) != len(assets) or len(scores) < 2:
        return result
    first, second = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:2]
    if (assets[first]["kind"] == "table" and scores[first] >= base.FLOOR
            and scores[first] - scores[second] >= base.MARGIN):
        return "candidates", [(assets[first]["key"], "semantic")]
    return EMPTY


def select(question, assets, ranker):
    text = question.lower().strip().rstrip(".?!")
    if re.search(r"\b(?:neither|nor)\b", text):
        return EMPTY
    sides = EXCLUDE.split(text)
    if len(sides) > 1:
        return _contrast(sides, assets)
    if base.BLOCK.search(text):
        return EMPTY
    if "," in text:
        # Keep v1 coordinated natural-language clauses. A comma-only list
        # must consist entirely of bounded literal lookups.
        text = re.sub(r",\s+and\b", " and", text)
        # The comma list grammar is A, B[, C] or A, B and C. Once a
        # conjunction has joined the clauses, keep any trailing punctuation
        # in the original clause so its content and IDs are still validated.
        if "," in text and not JOIN.search(text.partition(",")[0]):
            parts = re.split(r"\s*,\s*|\s+and\s+", text)
            if not 2 <= len(parts) <= base.LIMIT or not all(parts):
                return EMPTY
            result = base.select(" and ".join(parts), assets, None)
            return result if result[0] == "sources" and len(result[1]) == len(parts) else EMPTY
    components = _components(text, assets)
    if components is not None:
        return components
    if (ranker and re.fullmatch(r"(?:(?:locate|find|show|the|a) )*list of [a-z]+", text)
            and len(base._content(text)) == 1):
        return _inventory(text, assets, ranker)
    return base.select(text, assets, ranker)
