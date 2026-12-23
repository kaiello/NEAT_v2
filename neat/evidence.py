"""R51–R52. Authorized part recall before deterministic path selection."""
from dataclasses import dataclass
import math
import re

from . import intent, nlp, plan
from .core import require


LIMIT = 8
WINDOW = 256
OVERLAP = 48
RERANK = 96


@dataclass(frozen=True)
class Candidate:
    key: str
    part: int
    passage: str
    lexical: int
    semantic: float


@dataclass(frozen=True)
class Pool:
    targets: tuple[plan.Target, ...]
    inventory: nlp.Inventory
    choices: tuple[Candidate, ...]
    overflow: bool


def _windows(text):
    start = 0
    while start < len(text):
        end = start + WINDOW
        yield text[start:end]
        if end >= len(text):
            break
        start = end - OVERLAP


def passages(assets):
    """Keep a table header with each individual row, never adjacent row values."""
    for asset in assets:
        header = ""
        for i, p in enumerate(asset["parts"]):
            line = p["quote"]
            prefix = ""
            if asset["kind"] == "table":
                if line.startswith(("Table " + asset["key"] + " ", "Table " + asset["key"] + ":")):
                    header = line[:WINDOW]
                elif header:
                    prefix = header + "\n"
            for fragment in _windows(line):
                yield asset["key"], i, prefix + fragment


def _retrieve(target, bank, ranker):
    wanted = nlp.concepts(target.text)
    explicit = set(target.keys)
    eligible = [r for r in bank if r[0] not in target.exclusions]
    rows = [(key, part, text, len(wanted & terms)) for key, part, text, terms in eligible]
    # Preserve a stable passage order for the E5 session cache. A large inventory
    # is reduced lexically first, reserving priority for named roots.
    if len(rows) > RERANK:
        rows.sort(key=lambda row: (row[0] not in explicit, -row[3]))
        rows = rows[:RERANK]
    scores = ranker(target.text, [row[2] for row in rows]) if ranker and rows else [0.] * len(rows)
    require(isinstance(scores, (tuple, list)) and len(scores) == len(rows))
    winners = {}
    for (key, part, text, count), score in zip(rows, scores, strict=True):
        require(type(score) in (int, float) and math.isfinite(score) and -1 <= score <= 1)
        hit = Candidate(key, part, text, count, score)
        if key not in winners or (count, score) > (winners[key].lexical, winners[key].semantic):
            winners[key] = hit
    # Exact entities first. Interleave lexical and semantic leaders so a
    # paraphrase is not lost to a long tail of one-word overlaps.
    ordered = sorted(winners.values(), key=lambda c: (-c.lexical, -c.semantic, c.key))
    semantic = sorted(ordered, key=lambda c: -c.semantic) if ranker else ordered
    order = [winners[k] for k in target.keys if k in winners]
    order += [x for pair in zip(ordered, semantic) for x in pair]
    return list(dict.fromkeys(order))


def retrieve(question, assets, ranker) -> Pool:
    owners = set(re.findall(r"([a-z0-9-]+)['’]s\b", question.lower()))
    inv = nlp.Inventory(assets, owners)
    targets = plan.parse(question, inv)
    if not targets:
        return Pool((), inv, (), False)
    bank = [(key, part, passage, nlp.concepts(passage.lower()))
            for key, part, passage in passages(assets)]
    ranked = [_retrieve(t, bank, ranker) for t in targets]
    shortlist = {}
    for i in range(LIMIT):
        for hits in ranked:
            if i < len(hits) and len(shortlist) < LIMIT:
                shortlist.setdefault(hits[i].key, hits[i])
    # Never present a truncated lexical tie as an unambiguous selection.
    overflow = any(hits and hits[0].lexical and not target.keys and any(
        c.lexical == hits[0].lexical and c.key not in shortlist for c in hits)
        for target, hits in zip(targets, ranked))
    return Pool(targets, inv, tuple(shortlist.values()), overflow)


def _definition(text, inv, allowed):
    """A definition request must name the defining book and a literal term."""
    m = re.fullmatch(r"(?:how does|how did) (?:the )?([a-z][a-z0-9-]*) define (.+)", text)
    if not m:
        return None
    asset = inv.by_lower.get(m[2])
    if not asset or asset["key"] not in allowed or asset.get("document") != m[1]:
        return nlp.EMPTY
    key = asset["key"]
    if not all(node["kind"] == "definition" for node in inv.chains[key]):
        return nlp.EMPTY
    return "sources", [(key, "reference")]


def _caption(target, inv, allowed):
    """A bare caption description is one target even if several pages match."""
    if (target.modalities not in (("figure",), ("image",)) or target.identifiers
            or target.keys or target.excluded_text):
        return None
    text = target.text
    if (nlp.BLOCK.search(text) or intent.VISUAL_QUESTION.search(text)
            or re.search(r"\b(?:or|both|continu(?:e[sd]?|ation|ing)|two|interpretation|depict)\b", text)):
        return None
    framed = nlp._unframe(text, inv.docs)
    framed = re.sub(r"^where (?:can|could|may) i ", "", framed)
    command = intent.NAV_VERB.match(framed)
    if not command and not re.match(r"^(?:what|which|where)\b", framed):
        return None
    content = intent.NAV_VERB.sub("", framed)
    terms = nlp.words(content) - intent.NAV_WORDS - nlp.MODES.keys() - {
        "has", "captioned", "titled", "showing", "contains", "includes", "verbatim"}
    wanted = {nlp.singular(t) for t in terms}
    if not wanted:
        return None
    matches = []
    for asset in inv.pool(text, set()):
        if asset["kind"] != target.modalities[0]:
            continue
        if any(wanted <= {nlp.singular(t) for t in nlp.words(p["quote"].partition(":")[2])}
               for p in asset["parts"]):
            matches.append(asset["key"])
    if not matches:
        return nlp.EMPTY if nlp.JOIN.search(text) else None
    if not set(matches) <= allowed or len(matches) > nlp.LIMIT:
        return nlp.EMPTY
    if len(matches) > 1:
        return "ambiguous", sorted(matches)
    return "candidates", [(matches[0], "lexical")]


def _rows(asset):
    header = ""
    for part in asset["parts"]:
        line = part["quote"]
        if line.startswith(("Table " + asset["key"] + ":", "Table " + asset["key"] + " (continued):")):
            header = line.partition(":")[2]
        else:
            yield header.lower(), line.lower()


def _numeric(target, asset):
    """Bind literal dimensions and their qualifiers on the same numbered row."""
    text = target.text
    if intent.THRESHOLD.search(text):
        return None  # the existing contextual threshold grammar verifies comparisons
    terms = nlp.CODE.sub(" ", text)
    terms = re.sub(r"\b(?:in|from|within) (?:the )?" + re.escape(asset.get("document", "_"))
                   + r"\b", " ", terms)
    words = nlp.words(terms) - nlp.FUNCTION - {
        "give", "list", "lists", "listed", "according", "recorded", "specify", "specified",
        "row", "rows", "table", "as", "there", "count", "quantity", "number", "wide", "how"}
    words -= set(target.units)
    words -= set(target.values)
    terms = {nlp.singular(w) for w in words if not w.isdigit()}
    terms |= set(target.properties) - {"count"}
    exclude = {nlp.singular(w) for w in nlp.words(target.excluded_text) - nlp.FUNCTION}
    for title, line in _rows(asset):
        if not plan.NUMBER.search(line):
            continue
        tokens = {nlp.singular(w) for w in nlp.words(title + " " + line)}
        if not terms <= tokens or (exclude and exclude <= tokens):
            continue
        if not set(target.values) <= set(plan.NUMBER.findall(line)):
            continue
        if not all(re.search(r"(?<![a-z])" + re.escape(u) + r"\b", line) for u in target.units):
            continue
        if target.values and target.units and not all(
                re.search(r"(?<![\w.])" + re.escape(v) + r"\s*" + re.escape(u) + r"\b", line)
                for v, u in zip(target.values, target.units)):
            continue
        return True
    return False


def _table(target, inv, keys):
    if len(target.keys) != 1:
        return None
    key, = target.keys
    chain = inv.chains[key]
    if chain[-1]["kind"] != "table" or not (
            target.values or (target.excluded_text and target.properties)):
        return None
    if (key not in keys or target.exclusions or len(chain) != 1
            or any(code != key.lower() for code in target.identifiers)
            or nlp.BLOCK.search(target.text)
            or inv.by_key[key] not in inv.pool(target.text, set())):
        return nlp.EMPTY
    witness = _numeric(target, chain[-1])
    if witness is None:
        return None
    return ("sources", [(key, "reference")]) if witness else nlp.EMPTY


def decide(question, pool, ranker, *, trace=None):
    if not pool.targets or pool.overflow or not pool.choices:
        return nlp.EMPTY
    keys = {c.key for c in pool.choices}
    # The pinned projection describes roles and suffix families. Only short-
    # listed seeds can become answers, even when a destination is in context.
    inv = pool.inventory
    if len(pool.targets) == 1:
        target, = pool.targets
        if not target.excluded_text:
            named = _definition(target.text, inv, keys)
            if named is not None:
                return named
            captions = _caption(target, inv, keys)
            if captions is not None:
                return captions
    for t in pool.targets:
        result = _table(t, inv, keys)
        if result is not None and (result == nlp.EMPTY or len(pool.targets) == 1):
            return result
    context = keys | {k for t in pool.targets for k in t.exclusions}
    members = {a["key"] for k in context for a in inv.chains[k]}
    assets = [a for a in pool.inventory.assets if a["key"] in members]
    status, hits = nlp.select(question, assets, ranker, trace=trace)
    selected = hits if status == "ambiguous" else [k for k, _ in hits]
    if not set(selected) <= keys:
        return nlp.EMPTY
    return status, hits


def select(question, assets, ranker, *, trace=None):
    pool = retrieve(question, assets, ranker)
    if trace is not None:
        trace.update(targets=len(pool.targets), shortlist=len(pool.choices))
    return decide(question, pool, ranker, trace=trace)
