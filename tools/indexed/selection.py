"""R71. Bounded witnesses over a whole authorized inventory and indexed nominations."""
from dataclasses import dataclass
from itertools import islice
import re

from neat import evidence, intent, nlp, plan


@dataclass(frozen=True)
class Pick:
    key: str
    support: tuple[str, ...]
    redirect: bool = False
    detail: bool = False


# Similarity expansions such as bolted → closed have no witness authority.
_EQUIVALENTS = {w: nlp.STATES[w] for w in ("upstream", "downstream", "shut", "lamp")}


def _words(text: str) -> tuple[str, ...]:
    # Retain order, spatial words and repeated modifiers. Only use the existing
    # reader's directional and state vocabulary for descriptive navigation.
    return tuple(_EQUIVALENTS.get(w, nlp.singular(w)) for w in re.findall("[a-z0-9]+", text.lower()))


def within_budget(assets: list[dict]) -> bool:
    owners = {a["key"]: a for a in assets}
    return len(owners) <= evidence.LIMIT and next(
        islice(evidence.passages(owners.values()), evidence.RERANK, None), None) is None


class _ConflictingRows(Exception):
    """One table alone has more matching rows than the scalar request can bind."""


def _row(asset: dict, d: plan.Demand) -> tuple[str, ...]:
    """The supported scalar grammar is a named item and one bare integer."""
    t = d.target
    if len(t.values) > 1 or not d.caption:
        return ()
    wanted = tuple(nlp.singular(w) for w in d.caption)
    header, matches = None, []
    for p in asset["parts"]:
        line = p["quote"]
        if line.lower().startswith("table " + asset["key"].lower()):
            header = p
            continue
        if not header or p["page"] != header["page"]:
            continue
        title = header["quote"].partition(":")[2].lower()
        if ("%" in title or re.search(r"\b(?:percentage|pct)\b", title) or plan.UNIT.search(title)
                or nlp.words(title) & (plan.PROPERTIES - {"count", "quantity"})):
            continue
        match = re.fullmatch(r"([a-zA-Z][a-zA-Z -]*) ([0-9]+)", line)
        if not match or _words(match[1]) != wanted or (t.values and t.values != (match[2],)):
            continue
        matches.append((header["id"], p["id"]))
    if len(matches) > 1:
        raise _ConflictingRows
    return matches[0] if matches else ()


def _description(asset: dict, d: plan.Demand) -> tuple[str, ...]:
    t = d.target
    if asset["kind"] == "table":
        return _row(asset, d)
    if t.values or t.properties or d.redirect or not t.modalities:
        return ()
    visual = asset["kind"] in ("figure", "image")
    if visual and not (intent.NAV_VERB.match(t.text) or t.text.startswith(("which ", "where "))):
        return ()
    # Reject relations the demand parser would remove as framing.
    request = re.sub(r"\b(upstream|downstream) of\b", r"\1", t.text)
    if (re.search(r"\b(?:in|at|by|from|of|within|into)\b", request)
            or visual and re.search(r"\bto\b", request)):
        return ()
    wanted = tuple(_EQUIVALENTS.get(w, w) for w in d.caption)
    if wanted[:1] == ("about",):
        wanted = wanted[1:]
    if not wanted:
        return ()
    for p in asset["parts"]:
        line = p["quote"].partition(":")[2] if visual else p["quote"]
        if not visual and asset["kind"] == "definition":
            line = line.partition(":")[2]
        if nlp.NEGATION.search(line.lower()) or nlp.words(line) & {"no", "nor", "never"}:
            continue
        # Do not skip an intervening object or bind its modifiers to another
        # noun. Prose may use the full printed compound name for its head noun.
        words = [w for w in _words(line) if w not in {"a", "an", "the"}]
        if not visual:
            name = _words(asset["key"])
            if len(name) > 1 and name[-1] in wanted and not set(name[:-1]) & set(wanted):
                for i in range(len(words)):
                    if tuple(words[i:i+len(name)]) == name:
                        words[i:i+len(name)] = [name[-1]]
                        break
            words = [w for w in words if w != "to"]
            # A state clause may intervene before an explicit time relation.
            for i in range(len(words)-2):
                if (words[i] in ("stay", "remain", "turn") and words[i+1] in ("on", "off")
                        and words[i+2] in ("before", "after") and words[i+2] in wanted):
                    del words[i:i+2]
                    break
        if any(tuple(words[i:i+len(wanted)]) == wanted for i in range(len(words))):
            return (p["id"],)
    return ()


def _witness(asset: dict, d: plan.Demand, terminal: dict) -> Pick | None:
    t, key, kind = d.target, asset["key"], asset["kind"]
    if (set(t.modalities) - {kind} or d.sources - {asset.get("document")}
            or (d.destinations | set(t.destinations)) - {terminal.get("document")}
            or d.pair or d.continuation
            or t.units or set(t.properties) - {"count"} or t.exclusions
            or (intent.CAPTION.search(t.text) and kind not in ("figure", "image"))):
        return None
    if d.terms or t.values or t.properties:
        if "see" in asset or d.redirect:
            return None
        proof = _description(asset, d)
        return Pick(key, proof, detail=True) if proof else None
    if not t.keys or (d.redirect and kind not in ("definition", "text")):
        return None
    return Pick(key, tuple(p["id"] for p in asset["parts"]), d.redirect)


def _matches(target: plan.Target, inv: nlp.Inventory, owners: list[str]) -> list[Pick]:
    demand = plan.demand(target, inv)
    if not demand or target.excluded_text:
        return []
    if target.identifiers and tuple(k.lower() for k in target.keys) != target.identifiers:
        return []
    if not target.keys and not target.modalities:
        return []
    if target.keys and not set(target.keys) <= set(owners):
        return []
    # Select from native nominations. Independently veto an omitted
    # competitor anywhere in the eligible inventory, even below ANN depth.
    try:
        picks = [p for k in target.keys or owners if (p := _witness(inv.by_key[k], demand, inv.chains[k][-1]))]
        if picks and not target.keys and any(_witness(a, demand, inv.chains[k][-1]) for k, a in inv.by_key.items()
                                             if k not in owners):
            return []
        return picks
    except _ConflictingRows:
        return []


def select(question: str, assets: list[dict], ranked: list[str]) -> tuple[str, list]:
    inv = nlp.Inventory(assets)
    owners = list(dict.fromkeys(ranked))[:evidence.LIMIT]
    allowed = set(owners)
    if not owners or not allowed <= inv.by_key.keys():
        return nlp.EMPTY
    raw = question.lower().strip()
    text = " ".join(raw.split()).rstrip("?.!")
    term = re.sub(r"^(?:what is |show |find |open |look up )", "", text)
    payload = re.sub(r"^(?:what is |show |find |open |look up )", "", raw)
    literal = next((inv.by_lower[v] for v in (raw, payload, text, term) if v in inv.by_lower), None)
    if literal:
        key = literal["key"]
        if key not in allowed or not within_budget([literal]):
            return nlp.EMPTY
        return "verified", [Pick(key, tuple(p["id"] for p in literal["parts"]))]
    typed = re.fullmatch(r"(figure|image|table) ([a-z]+[0-9]+)", term)
    prefix = typed[2] if typed else term
    if prefix in inv.prefix and prefix not in inv.by_lower:
        family = sorted(k for k in inv.prefix[prefix] if not typed or inv.by_key[k]["kind"] == typed[1])
        return ("ambiguous", family) if 2 <= len(family) <= nlp.LIMIT and set(family) <= allowed else nlp.EMPTY
    # Reject unsupported punctuation before tokenization could erase units.
    if not re.fullmatch(r"[a-z0-9 ,'-]+", text):
        return nlp.EMPTY
    if (intent.PAGE.search(text) or re.search(r"\b(?:row|column|line)s?\b", text)) and plan.NUMBER.search(text):
        return nlp.EMPTY
    targets = plan.parse(question, inv)
    if not targets or (len(targets) > 1 and (any(not t.keys for t in targets) or
            len({(t.frames, t.sources, t.destinations, t.modalities) for t in targets}) != 1)):
        return nlp.EMPTY
    picks = []
    for t in targets:
        matches = _matches(t, inv, owners)
        if not 1 <= len(matches) <= nlp.LIMIT or any(p.key not in allowed for p in matches):
            return nlp.EMPTY
        if len(matches) > 1:
            if len(targets) != 1:
                return nlp.EMPTY
            return "ambiguous", sorted(p.key for p in matches)
        picks.extend(matches)
    if len(set(p.key for p in picks)) != len(picks):
        return nlp.EMPTY
    # Count only the owners needing proof, after discovery and competition.
    if not within_budget([inv.by_key[p.key] for p in picks]):
        return nlp.EMPTY
    return "sources", picks
