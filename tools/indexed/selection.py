"""R71. Bounded witnesses over a whole authorized inventory and indexed nominations."""
from dataclasses import dataclass, replace
from itertools import islice
import re

from neat import evidence, intent, nlp, plan
from tools.assets8a import contract


@dataclass(frozen=True)
class Pick:
    key: str
    support: tuple[str, ...]
    redirect: bool = False
    detail: bool = False
    terminal_kind: str = ""
    documents: frozenset[str] = frozenset()
    navigation: bool = False


def text_key(text: str, *, typed: bool = False) -> str:
    """One complete catalog address, never a suffix or an answer request."""
    match = re.fullmatch(r"(?:show|open|find|look up) (text )?([a-z][a-z0-9]*(?:[._-][a-z0-9]+)*)", text)
    return match[2] if match and (match[1] or not typed) and re.search("[0-9]", match[2]) else ""


def polite_command(text: str) -> str | None:
    """Remove at most one please per edge, only around a complete text command."""
    command = re.sub(r"^please,? |,? please$", "", text)
    return command if command != text and text_key(command) else None


HEADING = re.compile(r"(.+?)(?:[.:] | [–—] )(.+)")
_VERB = re.compile(r"^(?:what is |show |find |open |look up )")


def _literals(question: str) -> tuple[str, str, str, str]:
    raw = question.lower().strip()
    text = " ".join(raw.split()).rstrip("?.!")
    return raw, _VERB.sub("", raw), text, _VERB.sub("", text)


def _catalog_literals(original: str) -> set[str]:
    """A framing word may itself be part of an eligible literal key."""
    literals = _literals(" ".join(original.split()))
    raw, _, clean, _ = literals
    forms = set(literals)
    command = polite_command(clean) or clean
    if key := text_key(command):
        # Full command, unframed command, payload and address can each
        # own the suffix or the final punctuation. Use these only to veto.
        before, _, after = clean.partition(command)
        stems = (before + command, command, _VERB.sub("", command), key)
        forms.update(stem + end + mark for stem in stems for end in ("", after) for mark in ("", raw[len(clean):]))
    return forms


def literal_collision(text: str, assets: list[dict], *, original: str) -> bool:
    """Veto competing complete addresses on the authorized inventory before ranking."""
    key = text_key(text)
    if not key:
        return False
    forms = _catalog_literals(original)
    forms.update((text, _VERB.sub("", text)))
    forms.discard(key)
    # The short ID can be a genuine printed target. It competes with
    # catalog text only when that exact text address also exists.
    has_text = any(a["kind"] == "text" and a["key"].lower() == key for a in assets)
    for asset in assets:
        if " ".join(asset["key"].lower().split()) in forms:
            return True
        label = printed_identity(asset)
        if label:
            name = " ".join(label[1].split())
            if name in forms or has_text and name == key:
                return True
    return False


def text_candidates(text: str, assets: list[dict], *, original: str) -> list[dict] | None:
    """All eligible owners, [] on a veto, None outside catalog navigation."""
    key = text_key(text)
    if not key:
        return None
    if literal_collision(text, assets, original=original):
        return []
    matches = [a for a in assets if a["key"].lower() == key]
    if not any(a["kind"] == "text" for a in matches):
        return [] if text_key(text, typed=True) else None
    return matches if all(a["kind"] == "text" for a in matches) else []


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


def caption(line: str) -> tuple[str, str, bool, str] | None:
    """Match inventory typography. Keep the older colon-only image and word IDs."""
    line = line.lower()
    parsed = contract.caption(line)
    if parsed:
        return parsed
    match = re.fullmatch(r"(figure|image|table) ([a-z0-9.-]+)( \(continued\))?: (.+)", line)
    if match and (match[1] == "image" or match[2].isalpha()):
        return match[1], match[2], bool(match[3]), match[4]
    return None


def printed_identity(asset: dict) -> tuple[str, str] | None:
    """Use the maximal printed identifier or full heading, never the routing key."""
    kind = asset["kind"]
    part = asset["parts"][0]
    line = part["quote"].lower()
    if kind == "definition":
        match = HEADING.fullmatch(line)
        return (kind, match[1]) if match else None
    if kind in ("figure", "image", "table") and part.get("role", "caption") == "caption":
        label = caption(line)
        if label and label[0] == kind and not label[2]:
            return label[:2]
    return None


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
            parsed = caption(line)
            header = p if parsed and parsed[:2] == ("table", asset["key"].lower()) else None
            title = parsed[3] if header else ""
            continue
        if not header or p["page"] != header["page"]:
            continue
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
    request = re.sub(r"\b(?:pages?|captions?) of\b", " ", request)
    if (re.search(r"\b(?:in|at|by|from|of|within|into)\b", request)
            or visual and re.search(r"\bto\b", request)):
        return ()
    wanted = tuple(_EQUIVALENTS.get(w, w) for w in d.caption)
    if wanted[:1] == ("about",):
        wanted = wanted[1:]
    if not wanted:
        return ()
    plural = visual and re.search(r"\b(?:pages|captions)\b", t.text)
    matches = []
    for p in asset["parts"]:
        line = p["quote"]
        if visual:
            parsed = caption(line)
            if not parsed or parsed[0] != asset["kind"]:
                continue
            line = parsed[3]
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
            matches.append(p["id"])
            if not plural:
                break
    return tuple(matches)


def _whole_object(asset: dict, text: str) -> bool:
    """Only an explicit request for the entire named view can include unmatched pages."""
    match = re.fullmatch(r"(?:all|both|two) (?:original |printed )?(?:pages|captions) "
                         r"(?:for|of) (?:the )?(.+) ([a-z]+)", intent.NAV_VERB.sub("", text))
    if not match or nlp.MODES.get(match[2]) != asset["kind"]:
        return False
    parsed = caption(asset["parts"][0]["quote"])
    return bool(parsed and parsed[:3] == (asset["kind"], asset["key"].lower(), False)
                and _words(match[1]) == _words(parsed[3]))


def _roles(t: plan.Target) -> tuple[plan.Target, str] | None:
    """Only split unambiguous destination slots around a named reference."""
    edge = nlp.REDIRECT.search(t.text)
    if not edge or len(t.keys) != 1:
        return t, ""
    left, right = t.text[:edge.start()], t.text[edge.end():]
    name = nlp.literal(left, t.keys[0].lower())
    if not name:
        return None
    before, after = left[:name.start()], left[name.end():]
    front = re.match(r"^(?:which|what) ([a-z]+) (?=does |do |did )", before)
    tail = re.match(r"^ to (?:a |an |the )?([a-z]+)\b", right)
    dest = ""
    if front and front[1] in nlp.MODES:
        dest = nlp.MODES[front[1]]
        before = before[:front.start(1)] + before[front.end(1):]
    if tail and tail[1] in nlp.MODES:
        if dest:
            return None
        dest = nlp.MODES[tail[1]]
        right = right[:tail.start(1)] + right[tail.end(1):]
    if nlp.words(right) & nlp.MODES.keys():
        return None
    modes = []
    # A source type must immediately precede or follow the literal entry.
    pre = re.search(r"\b([a-z]+) $", before)
    post = re.match(r"^ ([a-z]+)\b", after)
    if pre and pre[1] in nlp.MODES:
        modes.append(nlp.MODES[pre[1]])
        before = before[:pre.start()]
    if post and post[1] in nlp.MODES:
        modes.append(nlp.MODES[post[1]])
        after = after[post.end():]
    if nlp.words(before + " " + after) & nlp.MODES.keys():
        return None
    # Keep unknown modifiers in place for plan.demand to reject.
    text = before + name[0] + after + edge[0] + right
    return replace(t, text=text, modalities=tuple(modes)), dest


def _captions(asset: dict, d: plan.Demand) -> tuple[str, ...]:
    """One opener and strictly later continuations. Table cells are not pages."""
    kind, key = asset["kind"], asset["key"]
    if kind not in ("figure", "image", "table"):
        return ()
    captions, page = [], 0
    for part in asset["parts"]:
        if part.get("role") == "row":
            continue
        if "role" in part and part["role"] != ("continuation" if captions else "caption"):
            return ()
        if kind == "table" and captions and "role" not in part and not part["quote"].lower().startswith("table "):
            continue
        label = caption(part["quote"])
        if part["page"] <= page or not label or label[:3] != (kind, key.lower(), bool(captions)):
            return ()
        captions.append(part["id"])
        page = part["page"]
    if d.pair and (len(captions) != 2 or d.continuation):
        return ()
    return tuple(captions[1:] if d.continuation else captions)


def _witness(asset: dict, d: plan.Demand, terminal: dict, dest: str) -> Pick | None:
    t, key, kind = d.target, asset["key"], asset["kind"]
    documents = d.destinations | frozenset(t.destinations)
    if (set(t.modalities) - {kind} or d.sources - {asset.get("document")}
            or (not (d.redirect and terminal is asset) and documents - {terminal.get("document")})
            or (dest and terminal is not asset and terminal["kind"] != dest)
            or t.units or set(t.properties) - {"count"} or t.exclusions):
        return None
    detail = bool(d.terms or t.values or t.properties)
    if detail:
        if "see" in asset or d.redirect:
            return None
        proof = _description(asset, d)
        if not proof:
            return None
    elif not t.keys or (d.redirect and kind not in ("definition", "text")):
        return None
    else:
        proof = tuple(p["id"] for p in asset["parts"])
    if intent.PAGE.search(t.text):
        if d.redirect or "see" in asset or (detail and (d.continuation or kind == "table")):
            return None
        captions = _captions(asset, d)
        if not captions:
            return None
        # A page satisfying the description does not prove its siblings.
        if not detail or _whole_object(asset, t.text):
            proof = captions
        elif d.pair and len(proof) != 2:
            return None
    return Pick(key, proof, d.redirect, detail, dest, documents)


def _matches(target: plan.Target, inv: nlp.Inventory, owners: list[str]) -> list[Pick]:
    roles = _roles(target)
    if not roles:
        return []
    target, dest = roles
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
        picks = [p for k in target.keys or owners if (p := _witness(inv.by_key[k], demand, inv.chains[k][-1], dest))]
        if picks and not target.keys and any(_witness(a, demand, inv.chains[k][-1], dest) for k, a in inv.by_key.items()
                                             if k not in owners):
            return []
        return picks
    except _ConflictingRows:
        return []


def select(question: str, assets: list[dict], ranked: list[str], *,
           keep_matches: bool = False, text_navigation: bool = False) -> tuple[str, list]:
    inv = nlp.Inventory(assets)
    owners = list(dict.fromkeys(ranked))[:evidence.LIMIT]
    allowed = set(owners)
    if not owners or not allowed <= inv.by_key.keys():
        return nlp.EMPTY
    forms = _literals(question)
    raw, _, text, term = forms
    command = (polite_command(text) or text) if text_navigation else text
    passages = text_candidates(command, assets, original=question) if text_navigation else None
    if passages is not None:
        strict = command != text or text_key(command, typed=True)
        if (len(passages) != 1 or len(inv.by_lower) != len(assets)
                or strict and " ".join(raw.split()).removesuffix("?") != text):
            return nlp.EMPTY
        literal, = passages
    else:
        literal = next((inv.by_lower[v] for v in forms if v in inv.by_lower), None)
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
    subject = intent.NAV_VERB.sub("", text).removeprefix("the ")
    if subject not in inv.by_lower and subject not in inv.families:
        subject = nlp.singular(subject)
    if subject in inv.families and subject not in inv.by_lower:
        siblings = inv.families[subject].values()
        family = sorted(a["key"] for a in siblings)
        if (len(family) <= nlp.LIMIT and set(family) <= allowed
                and all(a["kind"] == "definition" for a in siblings)):
            return "ambiguous", family
        return nlp.EMPTY
    # Reject unsupported punctuation before tokenization could erase units.
    if not re.fullmatch(r"[a-z0-9 ,'-]+", text):
        return nlp.EMPTY
    text = intent.PAIR.sub(lambda m: m[0].replace("2 ", "both "), text)
    if (intent.PAGE.search(text) or re.search(r"\b(?:row|column|line)s?\b", text)) and plan.NUMBER.search(text):
        return nlp.EMPTY
    targets = plan.parse(text, inv)
    if not targets or (len(targets) > 1 and (any(not t.keys for t in targets) or
            len({(t.frames, t.sources, t.destinations) for t in targets}) != 1)):
        return nlp.EMPTY
    picks, shared = [], ()
    for i, t in enumerate(targets):
        if len(targets) > 1:
            if intent.PAGE.search(t.text) or nlp.REDIRECT.search(t.text):
                return nlp.EMPTY
            if t.modalities:
                shared = t.modalities
                if not i and len(targets) == 2:
                    both = re.search(r"\bboth ([a-z]+s)\b", t.text)
                    if both and both[1] in nlp.MODES:
                        if targets[1].modalities and targets[1].modalities != shared:
                            return nlp.EMPTY
                        t = replace(t, text=t.text[:both.start()] + t.text[both.start(1):])
            elif shared:
                t = replace(t, modalities=shared)
        matches = _matches(t, inv, owners)
        if not 1 <= len(matches) <= nlp.LIMIT or any(p.key not in allowed for p in matches):
            return nlp.EMPTY
        if len(matches) > 1:
            if len(targets) != 1:
                return nlp.EMPTY
            # V1 must validate the original witnesses before reducing them to choices.
            if keep_matches:
                return "ambiguous", sorted(matches, key=lambda p: p.key)
            return "ambiguous", sorted(p.key for p in matches)
        picks.extend(matches)
    # The parser shares a type across bare list members, never a content
    # condition. Decline coordinated detail until each member can bind it.
    if len(picks) > 1 and any(p.detail for p in picks):
        return nlp.EMPTY
    if len(set(p.key for p in picks)) != len(picks):
        return nlp.EMPTY
    # Count only the owners needing proof, after discovery and competition.
    if not within_budget([inv.by_key[p.key] for p in picks]):
        return nlp.EMPTY
    return "sources", picks
