"""R51–R52. Authorized part recall before deterministic path selection."""
from dataclasses import dataclass
from itertools import islice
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


def _vote_windows(target: plan.Target, inv: nlp.Inventory, windows: list, score, expanded: bool):
    """Fuse bounded real windows. Only a printed reference can transfer a vote upstream."""
    texts = {i: w[2] for i, w in enumerate(windows)}
    scores = None
    if score:
        values = score(target.text, list(texts.values()))
        require(isinstance(values, (tuple, list)) and len(values) == len(texts))
        scores = dict(zip(texts, values, strict=True))
    ranks = intent.fuse(target.text, texts, scores)
    # Maintain the real owner's best window. If a terminal nominated its
    # parent, that parent's candidate must still cite its own printed edge.
    original = {}
    for i, (key, part, passage) in enumerate(windows):
        original.setdefault(key, Candidate(key, part, passage, 0, 0.))
    best, votes = {}, {}
    for i, value in ranks:
        key, part, passage = windows[i]
        if key not in best:
            overlap = len(nlp.concepts(target.text) & nlp.concepts(passage.lower()))
            best[key] = Candidate(key, part, passage, overlap, scores[i] if scores else 0.)
        votes[key] = max(votes.get(key, 0.), value)
    if expanded:
        for key, chain in inv.chains.items():
            terminal = chain[-1]["key"]
            if len(chain) > 1 and terminal in best:
                votes[key] = max(votes.get(key, 0.), votes[terminal])
    # Reserve whole keys and prefix families. A free-text match can neither
    # repair an unknown ID nor nominate a different suffix for an exact ID.
    priority = list(target.keys)
    for name in target.identifiers:
        if name not in inv.by_lower:
            priority.extend(inv.prefix.get(name, ()))
    ordered = list(dict.fromkeys(priority + sorted(votes, key=lambda k: (-votes[k], k))))
    return [best.get(k, original[k]) for k in ordered if k not in target.exclusions], votes


def window_pool(question: str, assets: list[dict], score, expanded: bool = True,
                *, aliases: dict[str, str] | None = None) -> Pool:
    require(1 <= len(assets) <= 128)
    owners = set(re.findall(r"([a-z0-9-]+)['’]s\b", question.lower()))
    inv = nlp.Inventory(assets, owners)
    targets = plan.reviewed(question, inv, aliases)
    windows = list(islice(passages(assets), RERANK + 1))
    if not targets or len(windows) > RERANK:
        return Pool(targets, inv, (), bool(targets))
    ranked = [_vote_windows(t, inv, windows, score, expanded) for t in targets]
    picks = {}
    for i in range(LIMIT):
        for choices, _ in ranked:
            if i < len(choices) and len(picks) < LIMIT:
                picks.setdefault(choices[i].key, choices[i])
    overflow = any(choices and not t.keys and any(
        c.key not in picks and votes.get(c.key) == votes.get(choices[0].key)
        for c in choices) for t, (choices, votes) in zip(targets, ranked, strict=True))
    return Pool(targets, inv, tuple(picks.values()), overflow)


@dataclass(frozen=True)
class Witness:
    """A nomination records the actual edge, header, row or caption identities."""
    demand: plan.Demand
    key: str
    route: tuple[str, ...]
    support: tuple[str, ...]


def _tokens(text: str) -> set[str]:
    return {nlp.singular(word) for word in nlp.words(text)}


def _row_ids(demand: plan.Demand, asset: dict) -> tuple[str, ...]:
    target = demand.target
    count = "count" in target.properties
    # Only an unambiguous scalar can be bound in this row grammar.
    if (len(target.values) > 1 or len(target.units) > 1 or len(target.properties) > 1
            or (count and (not demand.terms or target.units))):
        return ()
    header = None
    for p in asset["parts"]:
        line = p["quote"].lower()
        if line.startswith("table " + asset["key"].lower()):
            header = p
            continue
        if header is None or header["page"] != p["page"]:
            continue
        numbers = plan.NUMBER.findall(line)
        if len(numbers) != 1 or (target.values and tuple(numbers) != target.values):
            continue
        if count and (not demand.terms <= _tokens(line) or not re.search(r"\s\d+$", line)
                      or _tokens(line) & plan.PROPERTIES):
            continue
        if target.units and not re.search(r"(?<![\w.])" + re.escape(numbers[0]) + r"\s*"
                                          + re.escape(target.units[0]) + r"\b", line):
            continue
        if demand.terms <= _tokens(header["quote"].partition(":")[2] + " " + line):
            return (header["id"], p["id"])
    return ()


def _support(demand: plan.Demand, end: dict) -> tuple[str, ...]:
    t, parts = demand.target, end["parts"]
    if t.alias and (end["kind"] != "definition" or len(parts) != 1 or
                    parts[0]["quote"] != f"{end['key']}: Also called {t.alias}."):
        return ()
    kind = end["kind"]
    if set(t.modalities) - {kind} or (intent.CAPTION.search(t.text) and kind not in ("image", "figure")):
        return ()
    if kind in ("figure", "image") and not demand.redirect and not intent.CAPTION.search(t.text):
        framed = nlp._unframe(t.text, demand.sources | demand.destinations)
        if not intent.NAV_VERB.match(framed) and not re.match(r"^(?:where|which)\b", framed):
            return ()
    if demand.pair or demand.continuation:
        pages = {p["page"] for p in parts}
        if (len(pages) < 2 or (demand.pair and len(pages) != 2)
                or not any("(continued):" in p["quote"] and p["page"] != parts[0]["page"]
                           for p in parts[1:])):
            return ()
    detail = t.properties or t.units or t.values
    if kind == "table" and (detail or demand.terms):
        return _row_ids(demand, end)
    if detail:
        return ()
    if demand.terms:
        if kind not in ("figure", "image"):
            return ()
        for p in parts[1:] if demand.continuation else parts:
            line = p["quote"].partition(":")[2].lower()
            sequence = (nlp.singular(w) for w in re.findall("[a-z0-9]+", line))
            if demand.terms <= _tokens(line) and all(word in sequence for word in demand.caption):
                return (p["id"],)
        return ()
    return tuple(p["id"] for p in parts)


def _matches(demand: plan.Demand, inv: nlp.Inventory) -> list[Witness]:
    t = demand.target
    family = ()
    if t.identifiers:
        if len(t.identifiers) != 1:
            return []
        code, = t.identifiers
        if code not in inv.by_lower:
            family = inv.prefix.get(code, ())
            if len(family) < 2 or t.keys or demand.terms:
                return []
        elif not t.keys or t.keys[0].lower() != code:
            return []
    if not t.keys and not family and (not demand.terms or not (
            demand.redirect or intent.CAPTION.search(t.text) or t.modalities)):
        return []
    matches = []
    for key in t.keys or family or inv.chains:
        chain = inv.chains[key]
        start, end = chain[0], chain[-1]
        if (demand.redirect and len(chain) == 1) or (not t.keys and not demand.redirect and len(chain) > 1):
            continue
        if demand.sources - {start.get("document")} or demand.destinations - {end.get("document")}:
            continue
        support = _support(demand, end)
        if support:
            edges = tuple(a["parts"][0]["id"] for a in chain[:-1])
            matches.append(Witness(demand, key, tuple(a["id"] for a in chain), edges + support))
    # An incomplete identifier can only ask for clarification.
    return [] if family and len(matches) < 2 else matches


def grounded(pool: Pool, semantic: bool) -> tuple[str, list, tuple[Witness, ...]]:
    """R57. Veto omissions and ties against the full authorized inventory."""
    refuse = ("abstained", [], ())
    if not pool.targets or pool.overflow or not pool.choices:
        return refuse
    # A modifier on a coordinated list may govern every member. Permit
    # only independently named entries with a common scope and type.
    if len(pool.targets) > 1:
        frames = {(t.frames, t.sources, t.destinations, t.modalities) for t in pool.targets}
        if len(frames) != 1 or any(not t.keys for t in pool.targets):
            return refuse
    allowed = {c.key for c in pool.choices}
    proofs = []
    for target in pool.targets:
        demand = plan.demand(target, pool.inventory)
        matches = _matches(demand, pool.inventory) if demand else []
        if not matches or len(matches) > nlp.LIMIT or any(m.key not in allowed for m in matches):
            return refuse
        if len(matches) > 1:
            if len(pool.targets) > 1:
                return refuse
            return "ambiguous", sorted(m.key for m in matches), tuple(matches)
        proofs.extend(matches)
    if len(set(m.key for m in proofs)) != len(proofs):
        return refuse
    mode = "hybrid" if semantic else "lexical"
    seeds = [(m.key, "reference" if m.demand.target.keys and not m.demand.target.alias else mode)
             for m in proofs]
    return ("sources" if all(b == "reference" for _, b in seeds) else "candidates"), seeds, tuple(proofs)


def recheck(question: str, assets: list[dict], pool: Pool, semantic: bool, decision: tuple,
            *, aliases: dict[str, str] | None = None) -> None:
    """Reconstruct witnesses from the reopened projection without a second ranking call."""
    owners = set(re.findall(r"([a-z0-9-]+)['’]s\b", question.lower()))
    inv = nlp.Inventory(assets, owners)
    bank = set(passages(assets))
    require(all((c.key, c.part, c.passage) in bank for c in pool.choices))
    fresh = Pool(plan.reviewed(question, inv, aliases), inv, pool.choices, pool.overflow)
    require(grounded(fresh, semantic) == decision)
