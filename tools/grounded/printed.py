"""R71. Final identity veto over a complete, authorized, source-verified member."""
from collections import defaultdict
from dataclasses import replace
import re
from unicodedata import category, normalize

from neat import intent, nlp
from tools.indexed import selection

ARTICLE = re.compile(r"^(?:the|a|an) ")
HEADING = re.compile(r"(.+?)(?:[.:] | [–—] )(.+)")
_WORD = re.compile(r"[^\W_]+")
SOURCE = re.compile(r"how does the ([a-z0-9-]+) define (.+)")
_SCOPE = re.compile(r"(.+) (?:from|in|within) (?:the )?([a-z0-9-]+)")
ID = re.compile(r"(?=[a-z0-9.-]*[0-9])[a-z0-9]+(?:[.-][a-z0-9]+)*")
_VISUAL = {"figure", "image", "table"}


def body_words(text: str) -> tuple[str, ...]:
    """Preserve every content word in order, including relational words."""
    if not re.fullmatch("[a-z]+(?: [a-z]+)*", text) or nlp.NEGATION.search(text):
        return ()
    return tuple(ARTICLE.sub("", text).split())


def caption_claim(text: str) -> tuple[str, str, tuple] | None:
    """Typed opening ID or a complete descriptive caption request."""
    frame = re.fullmatch(
        r"(?:which |where(?:'s| is) |i(?:'m| am) looking for |take me to |show |find |open )?"
        r"(?:the )?([a-z]+) (?:of |about |(?:that )?(?:shows|lists|contains) )?(.+)", text)
    if not frame or (kind := nlp.MODES.get(frame[1])) not in _VISUAL:
        return None
    code = ID.fullmatch(frame[2])
    wanted = body_words(frame[2])
    if code:
        return (kind, code[0], ()) if text.endswith(frame[1] + " " + code[0]) else None
    return (kind, "", wanted) if len(wanted) >= 2 else None


def _reference(text: str, *, anywhere: bool = False) -> bool:
    """Classify whole words on a disposable copy. Never normalize a source ID or quote."""
    # Folding a symbol into letters can erase a printed word boundary.
    views = (text,) if text.isascii() else (text, normalize("NFKC", text))
    for view in views:
        if not view.isascii():
            # Modifier letters include apostrophe-like delimiters.
            view = "".join(" " if category(c) == "Lm" else c for c in view)
        words = _WORD.findall(view.casefold())
        if "see" in (words if anywhere else words[:1]):
            return True
    return False


def terminal(asset: dict, *, catalog: bool = False) -> bool:
    """A See instruction can identify a route, never its final witness."""
    for part in asset["parts"]:
        line = part["quote"]
        heading = HEADING.fullmatch(line)
        body = heading[2] if heading else line
        # A catalog address, like a caption, supplies no reliable title boundary.
        uncertain = (catalog or part.get("role") in ("caption", "continuation")
                     or not heading and asset["kind"] == "definition")
        if (not any(ch.isalnum() for ch in body) or _reference(line, anywhere=uncertain)
                or _reference(body) or _reference(line.partition(":")[2])):
            return False
    return True


def identity(asset: dict) -> tuple[str, str] | None:
    """Use the maximal printed identifier or full heading, never the routing key."""
    kind = asset["kind"]
    part = asset["parts"][0]
    line = part["quote"].lower()
    if kind == "definition":
        match = HEADING.fullmatch(line)
        return (kind, match[1]) if match else None
    if kind in _VISUAL and part.get("role", "caption") == "caption":
        label = selection.caption(line)
        if label and label[0] == kind and not label[2]:
            return label[:2]
    return None


def nonrows(asset: dict) -> list[dict]:
    """Some legacy table projections omit roles on their plain rows."""
    if asset["kind"] != "table":
        return asset["parts"]
    return [p for i, p in enumerate(asset["parts"]) if p.get("role") != "row" and not (
        i and p.get("role") is None and not p["quote"].lower().startswith("table "))]


def _consistent(asset: dict, label: tuple) -> bool:
    for part in nonrows(asset)[1:]:
        role = part.get("role")
        parsed = selection.caption(part["quote"])
        if role not in (None, "continuation") or not parsed or parsed[:3] != (*label, True):
            return False
    return True


def _requested(subject: str) -> tuple[str, str]:
    """An explicit single target is independent of every candidate key."""
    if nlp.JOIN.search(subject) or nlp.REDIRECT.search(subject):
        return "", ""
    subject = subject.removeprefix("where is ").removeprefix("what is ").removeprefix("the ")
    noun, _, name = subject.partition(" ")
    kind = nlp.MODES.get(noun, "")
    if kind == "definition":
        return kind, name.removeprefix("of ").removeprefix("for ")
    if kind in _VISUAL:
        return kind, name if ID.fullmatch(name) or name.isalpha() else ""
    return "", subject if ID.fullmatch(subject) else ""


def _caption_matches(text: str, asset: dict, label: tuple) -> bool:
    claim = caption_claim(text)
    if not claim or claim[0] != label[0]:
        return False
    if claim[1]:
        return claim[1] == label[1]
    parsed = selection.caption(asset["parts"][0]["quote"])
    return bool(parsed and claim[2] == body_words(parsed[3].removesuffix(".")))


def text_owners(text: str, assets: list[dict]) -> list[dict] | None:
    """None leaves ordinary printed requests alone. An empty list vetoes a collision."""
    key = selection.text_key(text)
    if not key:
        return None
    matches = [a for a in assets if a["key"].lower() == key]
    if not any(a["kind"] == "text" for a in matches):
        return None
    if (any(a["kind"] != "text" for a in matches)
            or any(label[1] == key for a in assets if (label := identity(a)))):
        return []
    return matches


def admit(text: str, inv: nlp.Inventory, owners: set[str], proposal: tuple, *, inherited: bool) -> tuple:
    """A nomination cannot make a hidden printed alternative go away."""
    status, picks = proposal
    keys = [p if isinstance(p, str) else p.key for p in picks]
    if not keys or len(inv.assets) != len(inv.by_key) or not set(keys) <= owners:
        return nlp.EMPTY
    passages = text_owners(text, inv.assets)
    if passages is not None:
        if (not inherited or len(passages) != 1 or keys != [passages[0]["key"]]
                or status == "ambiguous" or picks[0].detail or picks[0].redirect
                or "see" in passages[0] or not terminal(passages[0], catalog=True)):
            return nlp.EMPTY
        return status, [replace(picks[0], navigation=True)]
    subject = intent.NAV_VERB.sub("", text)
    named = SOURCE.fullmatch(subject)
    scope = _SCOPE.fullmatch(subject) if not nlp.REDIRECT.search(subject) else None
    source = named[1] if named else scope[2] if scope else None
    mode, requested = _requested(scope[1] if scope else subject)
    if named:
        mode, requested = "definition", named[2]
    labels, groups = {}, defaultdict(list)
    for a in inv.assets:
        if source and a["document"].lower() != source:
            continue
        key, label = a["key"], identity(a)
        labels[key] = label
        if label:
            groups[label].append(a)
    # The same identifier can occur in several kinds. Neither the
    # catalog key nor the order of nominees supplies a missing type.
    modes = {k for k, name in groups if name == requested and (not mode or mode == k)}
    if len(modes) > 1 or not set(keys) <= labels.keys():
        return nlp.EMPTY
    for key in keys:
        asset, label = inv.by_key[key], labels[key]
        if mode and asset["kind"] != mode:
            return nlp.EMPTY
        if requested and (status != "ambiguous" or modes):
            # Indefinite articles are framing only when they do not
            # introduce a different printed heading.
            if not label or (label[1] != requested and not (
                    mode == "definition" and requested in ("a " + label[1], "an " + label[1])
                    and (mode, requested) not in groups)):
                return nlp.EMPTY
        if asset["kind"] == "text":
            # Numeric catalog keys outside the explicit grammar must not
            # become support via a less specific inherited passage request.
            if inherited and re.search("[0-9]", key) and nlp.literal(subject, key.lower()):
                return nlp.EMPTY
            continue
        if not label:
            return nlp.EMPTY
        kind, name = label
        if kind in _VISUAL and not _consistent(asset, label):
            return nlp.EMPTY
        if kind in _VISUAL and not inherited and not _caption_matches(text, asset, label):
            return nlp.EMPTY
        if inherited:
            # The inherited selector binds names to internal keys. Only
            # bare, untyped word navigation can ask for a catalog alias.
            alias = (kind in _VISUAL and subject == key.lower() and subject.isalpha()
                     and subject not in nlp.MODES and status == "verified")
            if name != key.lower() and not alias:
                return nlp.EMPTY
            if kind == "definition" and any(
                    k == kind and title != name and title.endswith(" " + name)
                    and title in subject and nlp.literal(subject, title) for k, title in groups):
                return nlp.EMPTY
        rivals = groups[label]
        if len(rivals) == 1 or (status == "ambiguous" and {a["key"] for a in rivals} <= set(keys)):
            continue
        # Only a simple name can turn a unique proposal into clarification.
        # A compound, detail or missing alternative cannot be disambiguated here.
        if (len(keys) != 1 or len(rivals) > nlp.LIMIT or not {a["key"] for a in rivals} <= owners
                or subject not in (name, "what is " + name, kind + " " + name)):
            return nlp.EMPTY
        return "ambiguous", sorted(a["key"] for a in rivals)
    return proposal
