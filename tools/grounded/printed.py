"""R71. Final identity veto over a complete, authorized, source-verified member."""
from collections import defaultdict
import re

from neat import intent, nlp
from tools.assets8a import contract
from tools.indexed import selection

HEADING = re.compile(r"(.+?)(?:[.:] | [–—] )(.+)")
SOURCE = re.compile(r"how does the ([a-z0-9-]+) define (.+)")
_SCOPE = re.compile(r"(.+) (?:from|in|within) (?:the )?([a-z0-9-]+)")
ID = re.compile(r"(?=[a-z0-9.-]*[0-9])[a-z0-9]+(?:[.-][a-z0-9]+)*")
_VISUAL = {"figure", "image", "table"}


def _caption(line: str) -> tuple[str, str, bool] | None:
    parsed = contract.parse(line)
    if parsed:
        kind, name, continued = parsed
        return kind, name.lower(), continued
    # The inventory grammar covers numeric figure/table captions. Allow
    # only an explicit colon-delimited label for images or word-only IDs.
    match = re.fullmatch(r"(figure|image|table) ([a-z0-9.-]+)( \(continued\))?: .+", line)
    if match and (match[1] == "image" or match[2].isalpha()):
        return match[1], match[2], bool(match[3])
    return None


def identity(asset: dict) -> tuple[str, str] | None:
    """Use the maximal printed identifier or full heading, never the routing key."""
    kind = asset["kind"]
    part = asset["parts"][0]
    line = part["quote"].lower()
    if kind == "definition":
        match = HEADING.fullmatch(line)
        return (kind, match[1]) if match else None
    if kind in _VISUAL and part.get("role", "caption") == "caption":
        label = _caption(line)
        if label and label[0] == kind and not label[2]:
            return label[:2]
    return None


def _consistent(asset: dict, label: tuple) -> bool:
    for part in asset["parts"][1:]:
        role = part.get("role")
        # Ordinary projected table rows predate explicit roles.
        if asset["kind"] == "table" and (role == "row" or
                role is None and not part["quote"].lower().startswith("table ")):
            continue
        if role not in (None, "continuation") or _caption(part["quote"].lower()) != (*label, True):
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
        return kind, name if ID.fullmatch(name) else ""
    return "", subject if ID.fullmatch(subject) else ""


def admit(text: str, inv: nlp.Inventory, owners: set[str], proposal: tuple, *, inherited: bool) -> tuple:
    """A nomination cannot make a hidden printed alternative go away."""
    status, picks = proposal
    keys = [p if isinstance(p, str) else p.key for p in picks]
    if not keys or not set(keys) <= owners:
        return nlp.EMPTY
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
    if not set(keys) <= labels.keys():
        return nlp.EMPTY
    for key in keys:
        asset, label = inv.by_key[key], labels[key]
        if mode and asset["kind"] != mode:
            return nlp.EMPTY
        if requested and status != "ambiguous":
            # Indefinite articles are framing only when they do not
            # introduce a different printed heading.
            if not label or (label[1] != requested and not (
                    mode == "definition" and requested in ("a " + label[1], "an " + label[1])
                    and (mode, requested) not in groups)):
                return nlp.EMPTY
        if asset["kind"] == "text":
            continue
        if not label:
            return nlp.EMPTY
        kind, name = label
        if kind in _VISUAL and not _consistent(asset, label):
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
