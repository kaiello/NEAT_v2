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


def _words(text: str) -> tuple[str, ...]:
    # Retain order, spatial words and repeated modifiers. Only use the existing
    # reader's directional and state vocabulary for descriptive navigation.
    return tuple(nlp.STATES.get(w, nlp.singular(w)) for w in re.findall("[a-z0-9]+", text.lower()))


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
    return matches[0] if len(matches) == 1 else ()


def _description(asset: dict, d: plan.Demand) -> tuple[str, ...]:
    t = d.target
    if asset["kind"] == "table":
        return _row(asset, d)
    if t.values or t.properties or d.redirect or not t.modalities:
        return ()
    visual = asset["kind"] in ("figure", "image")
    if visual and not (intent.NAV_VERB.match(t.text) or t.text.startswith(("which ", "where "))):
        return ()
    # plan.demand removes some prepositions used for document framing. Refuse
    # an unbound spatial relation instead of silently dropping it from a caption.
    if visual and re.search(r"\b(?:in|at|by|to|from|of|within|into)\b", t.text):
        return ()
    wanted = tuple(nlp.STATES.get(w, w) for w in d.caption)
    if wanted[:1] == ("about",):
        wanted = wanted[1:]
    if not wanted:
        return ()
    for p in asset["parts"]:
        line = p["quote"].partition(":")[2] if visual else p["quote"]
        words = iter(_words(line))
        if all(w in words for w in wanted):
            return (p["id"],)
    return ()


def _witness(asset: dict, d: plan.Demand) -> Pick | None:
    t, key, kind = d.target, asset["key"], asset["kind"]
    if (set(t.modalities) - {kind} or d.sources - {asset.get("document")}
            or d.destinations - {asset.get("document")} or d.pair or d.continuation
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


def _matches(target: plan.Target, inv: nlp.Inventory) -> list[Pick]:
    demand = plan.demand(target, inv)
    if not demand or target.excluded_text:
        return []
    if target.identifiers and tuple(k.lower() for k in target.keys) != target.identifiers:
        return []
    if not target.keys and not target.modalities:
        return []
    # Cheap independent competition check. A rank cutoff cannot decide
    # uniqueness. Omitted matches veto delivery even below the ANN depth.
    return [p for key in target.keys or inv.by_key if (p := _witness(inv.by_key[key], demand))]


def select(question: str, assets: list[dict], ranked: list[str]) -> tuple[str, list]:
    inv = nlp.Inventory(assets)
    owners = list(dict.fromkeys(ranked))[:evidence.LIMIT]
    allowed = set(owners)
    if not owners or not allowed <= inv.by_key.keys():
        return nlp.EMPTY
    text = " ".join(question.lower().split()).rstrip("?.!")
    term = re.sub(r"^(?:what is |show |find |open |look up )", "", text)
    literal = inv.by_lower.get(text) or inv.by_lower.get(term)
    if literal:
        key = literal["key"]
        if key not in allowed:
            return nlp.EMPTY
        return "verified", [Pick(key, tuple(p["id"] for p in literal["parts"]))]
    if term in inv.prefix:
        family = sorted(inv.prefix[term])
        return ("ambiguous", family) if 2 <= len(family) <= nlp.LIMIT and set(family) <= allowed else nlp.EMPTY
    # Reject unsupported punctuation before tokenization could erase units.
    if not re.fullmatch(r"[a-z0-9 ,'-]+", text):
        return nlp.EMPTY
    targets = plan.parse(question, inv)
    if not targets or (len(targets) > 1 and (any(not t.keys for t in targets) or
            len({(t.frames, t.sources, t.destinations, t.modalities) for t in targets}) != 1)):
        return nlp.EMPTY
    picks = []
    for t in targets:
        matches = _matches(t, inv)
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
    windows = evidence.passages([inv.by_key[p.key] for p in picks])
    if next(islice(windows, evidence.RERANK, None), None) is not None:
        return nlp.EMPTY
    return "sources", picks
