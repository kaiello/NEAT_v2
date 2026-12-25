"""R71. Member-local fallback witnesses. Similarity never authorizes support."""
import re

from neat import evidence, intent, nlp, plan
from tools.indexed import selection

# Screen the entire request before touching any index. Ordinary lookup
# and definition questions still need a separate positive witness.
_ACTION = re.compile(
    r"\b(?:calculat\w*|comput\w*|estimat\w*|predict\w*|deriv\w*|convert\w*|"
    r"design\w*|engineer\w*|optimi[sz]\w*|simulat\w*|diagnos\w*|troubleshoot\w*|"
    r"recommend\w*|prescribe\w*|certify|approve|verify compliance|"
    r"generate|create|build|propose|program|implement|write|code|script|cad|"
    r"should (?:i|we) (?:use|choose|select|install|set|connect|buy)|"
    r"interpret\w*|infer\w*|analy[sz]\w*|describe|explain|crop|zoom|enlarge|"
    r"step by step|how (?:to|do i|can i|should i|would i|would you|do you)|"
    r"(?:is|are) .+ (?:safe|compliant))\b")
_VISUAL = re.compile(r"\b(?:figure|image|photo|picture|illustration|drawing|diagram|schematic)s?\b")
_ARTICLE = re.compile(r"^(?:the|a|an) ")
_RELATION = re.compile(r"\b(?:" + intent.HOST_VERB + r"|shows?|showing|depicting|containing|displays?|mentions?|lists?)\b")
_ID = re.compile(r"(?=[a-z0-9.-]*[0-9])[a-z0-9]+(?:[.-][a-z0-9]+)*")
_DETAIL = re.compile(r"\b(?:rows?|columns?|values?|cells?|how to|why|work out|should we|"
                     r"would you choose|and (?:give|provide|tell|make|draft|suggest|draw))\b")
_MATH = re.compile(r"[+*/=×÷^−%]|\d\s*(?:-|x)\s*\d|\b(?:sum|product|difference|quotient) of\b|"
                   r"\b(?:percent(?:age)?|plus|minus|multiplied by|divided by|times)\b")
_LISTED = re.compile(r"how many [a-z -]+ are listed in (?:table )?[a-z]+[0-9]+[a-z]?")
_HEADING = re.compile(r"(.+?)(?:[.:] | [–—] )(.+)")
_SOURCE = re.compile(r"how does the ([a-z0-9-]+) define (.+)")


def _relation(text: str) -> bool:
    subject = intent.NAV_VERB.sub("", text)
    return bool(_RELATION.search(subject) and (subject.startswith("which ") or
                nlp.words(subject) & nlp.MODES.keys() or intent.PAGE.search(subject)))


def _view_request(text: str, subject: str) -> bool:
    words = nlp.words(text)
    if (text.startswith(("what ", "what's ", "how ", "why "))
            or words & (plan.PROPERTIES | plan.AXES.keys() |
                        {"mean", "depict", "imply", "entry", "entries", "dimensions", "percentage"})):
        return False
    # A reference after a type and a preposition is a possible
    # relationship target. "Pages of X" remains explicit navigation.
    for mode in re.finditer(r"\b([a-z]+) (?:in|on|of|with|from|for|about) ", subject):
        if mode[1] in nlp.MODES and re.search(r"\d", subject[mode.end():]):
            return False
    if not nlp.CODE.search(text):
        return True
    if "panel" in words:
        return False
    if text.startswith(("where ", "when ", "which ")) and not nlp.REDIRECT.search(text):
        location = re.fullmatch(r"where is (?:the )?(?:([a-z]+) )?([a-z0-9.-]+)", text)
        return bool(location and (not location[1] or location[1] in nlp.MODES) and _ID.fullmatch(location[2]))
    return True


def permitted(question: str, *, inventory: nlp.Inventory | None = None) -> bool:
    """Local preflight only. Bare names need a catalog already authorized by the caller."""
    text = " ".join(question.lower().replace("’", "'").split()).rstrip("?.!")
    if (_ACTION.search(text) or _DETAIL.search(text) or intent.VISUAL_QUESTION.search(text)
            or re.search(r"\b(?:or|and) (?:how|what|why|can|could|should|is|are)\b", text)):
        return False
    # A trailing "mean" can request a definition. Other metric words
    # and operations stay out of navigation, even for a known object.
    if _MATH.search(text) or intent.METRIC.search(_unframe(text).removesuffix(" mean")):
        return False
    if _LISTED.fullmatch(text):
        # Never interpret an arbitrary ID as a reviewed table.
        if inventory is None or not isinstance(inventory.by_lower, dict):
            return False
        table = inventory.by_lower.get(text.split()[-1])
        return bool(table and table["kind"] == "table")
    if nlp.COUNT_INTENT.search(text):
        return False
    words = nlp.words(text)
    if words & {"entry", "entries"}:
        if any(nlp.MODES.get(w) in ("table", "image", "figure") for w in words):
            return False
        # A catalog key need not resemble its printed number.
        if isinstance(inventory, nlp.Inventory) and any(
                inventory.by_key[k]["kind"] in ("table", "image", "figure") for k in inventory.mentions(text)):
            return False
    nav = intent.NAV_VERB.match(text)
    subject = text[nav.end():] if nav else text
    relation = _RELATION.search(subject)
    if relation and re.search(r"\d", subject[relation.end():]):
        return False
    if _ID.fullmatch(text):
        return True
    if nav and re.search(r"\b(?:how|if|whether|what|why|should)\b", subject):
        return False
    if (_VISUAL.search(text) or nlp.CODE.search(text)) and not _view_request(text, subject):
        return False
    if nav and not re.search(r"\b(?:give|provide|i want|i need)\b", nav[0]):
        return True
    frame = _unframe(text)
    if re.match(r"(?:definitions? of |(?:the )?(?:definition|meaning) of |define |entry for |"
                r"i(?:'m| am) looking for |(?:where|when) (?:do|does|is|are) |where's |"
                r"which (?:[a-z]+ )?(?:does|do) |(?:which|what) term means |"
                r"what do (?:you|they) call |is there a (?:name|term) for )", frame):
        return True
    if (frame.startswith("which ") and relation or _SOURCE.fullmatch(frame)
            or re.fullmatch(r"(?:what does .+ mean|what .+ is called|.+[.] what does that mean|"
                            r"which .+ do you mean)", frame)):
        return True
    if re.match(r"what(?: is|'s) (?:the )?(?:term|name) for ", frame):
        return True
    if re.fullmatch(r"what(?: is|'s) [a-z-]+(?: [a-z-]+){0,4}", frame):
        return not nlp.words(frame) & (plan.PROPERTIES | {"best", "correct", "ideal", "size", "formula"})
    return bool(inventory is not None and
                any(isinstance(group, dict) and text in group
                    for group in (inventory.by_lower, inventory.prefix, inventory.families)))


def _unframe(question: str) -> str:
    text = " ".join(question.lower().replace("’", "'").split()).rstrip("?.!")
    text = re.sub(r"(?:,? please| for me|,? in that order)$", "", text)
    return re.sub(r"^(?:please )?(?:(?:could|would|can) you |i(?:'d| would) like |"
                  r"(?:could|can|may) i see )?(?:please )?(?:(?:tell|give|show) me |remind me )?", "", text)


def _name(noun: str) -> str:
    return noun[1:-1] if len(noun) > 2 and noun[0] in ("'", '"') and noun[-1] == noun[0] else noun


def _body(text: str) -> tuple[str, ...]:
    """Preserve every content word in order, including relational words."""
    if not re.fullmatch("[a-z]+(?: [a-z]+)*", text) or nlp.NEGATION.search(text):
        return ()
    return tuple(_ARTICLE.sub("", text).split())


def _contains(text: str, wanted: tuple, *, purpose=False) -> bool:
    # Punctuation or extra details may veto uniqueness, never establish support.
    words = tuple(re.findall("[a-z]+", text))
    if purpose:
        words = _purpose(words)
    return bool(wanted) and any(words[i:i+len(wanted)] == wanted for i in range(len(words)))


def _purpose(words: tuple) -> tuple:
    """One transformation shared by positive proof and the broader rival check."""
    for i in range(1, len(words)-2):
        if words[i:i+2] == ("used", "to"):
            verb = words[i+2]
            if len(verb) < 4 or verb.endswith(("ie", "ye", "oe")):
                break
            gerund = verb.removesuffix("e") + "ing" if not verb.endswith("ee") else verb + "ing"
            return words[:i] + ("for", gerund) + words[i+3:]
    return words


def _choice(matches: list[selection.Pick], owners: set[str], *, family=False) -> tuple[str, list]:
    if not matches or len(matches) > nlp.LIMIT or any(p.key not in owners for p in matches):
        return nlp.EMPTY
    if len(matches) > 1:
        return "ambiguous", sorted(matches, key=lambda p: p.key)
    return nlp.EMPTY if family else ("sources", matches)


def _definitions(text: str, assets: list[dict], owners: set[str]) -> tuple[str, list] | None:
    """A printed headword or a complete one-passage description can identify a definition."""
    source = _SOURCE.fullmatch(text)
    if source:
        # The named document identifies the origin. Never silently
        # interpret a missing document as the current book.
        text = "define " + source[2]
    purpose = re.fullmatch(r"what(?:'s| is) (.+) for", text)
    if purpose:
        text = "define " + purpose[1]
    inverse = re.fullmatch(
        r"(?:(?:(?:which|what) term means|what do (?:you|they) call|"
        r"(?:what(?:'s| is) (?:the )?|is there a )(?:term|name) for) (.+)"
        r"|what (.+) is called)", text)
    named = re.fullmatch(
        r"(?:(?:what does (?:the term )?(.+) mean)|(?:what(?:'s| is) |which )?(?:the )?"
        r"(?:(?:definitions?|meaning) (?:of|for) |entry for |define )(.+)"
        r"|(?:i (?:saw|read|keep seeing|came across) )?['\"](.+?)['\"][.] what does that mean"
        r"|(.+) entry|which (.+) do you mean|what(?:'s| is) (.+))", text)
    if not (named or inverse):
        return None
    definitions = []
    for a in assets:
        if a["kind"] != "definition":
            continue
        quote = a["parts"][0]["quote"].lower()
        heading = _HEADING.fullmatch(quote)
        if heading:
            definitions.append((a, heading[1], heading[2].removesuffix(".")))
    if inverse:
        wanted = _body(inverse[1] or inverse[2])
        if len(wanted) < 2:
            return nlp.EMPTY
        expanded = _purpose(wanted)
        matches = []
        for a, _, body in definitions:
            printed = _body(body)
            if printed in (wanted, expanded):
                if len(a["parts"]) != 1 or body.startswith("see "):
                    return nlp.EMPTY
                matches.append(selection.Pick(a["key"], (a["parts"][0]["id"],), detail=True))
            elif (_contains(body, wanted) or _contains(body, expanded)
                  or _contains(body, expanded, purpose=True)):
                return nlp.EMPTY
        return _choice(matches, owners)
    subject = next(g for g in named.groups() if g)
    names = subject.split(" and ") if "definitions of " in text else [subject]
    if len(names) > nlp.LIMIT:
        return nlp.EMPTY
    picks = []
    for noun in names:
        term = _name(noun)
        # Resolve the complete printed name across the whole member
        # before considering an indefinite article or a family suffix.
        exact = any(title == term for _, title, _ in definitions)
        if term == noun and not exact:
            term = re.sub(r"^(?:a|an) ", "", term)
        matches, family = [], []
        for a, title, body in definitions:
            if source and a["document"].lower() != source[1]:
                continue
            if purpose and (title != term or "for" not in body.split()):
                continue
            suffix = title.partition(" ")[2]
            if term and (term == title or not exact and _ARTICLE.sub("", term) == suffix):
                pick = selection.Pick(a["key"], tuple(p["id"] for p in a["parts"]), terminal_kind="definition")
                (matches if term == title else family).append(pick)
        vote = _choice(matches or family, owners, family=not matches)
        if len(names) == 1:
            return vote
        if vote[0] != "sources":
            return nlp.EMPTY
        picks.extend(vote[1])
    return ("sources", picks) if len({p.key for p in picks}) == len(names) else nlp.EMPTY


def _caption(text: str, assets: list[dict], owners: set[str]) -> tuple[str, list] | None:
    """Match the whole opening title. No inference from images, cells or neighboring captions."""
    frame = re.fullmatch(
        r"(?:which |where(?:'s| is) |i(?:'m| am) looking for |take me to |show |find |open )?"
        r"(?:the )?([a-z]+) (?:of |about |(?:that )?(?:shows|lists|contains) )?(.+)", text)
    if not frame or (kind := nlp.MODES.get(frame[1])) not in ("figure", "image", "table"):
        return None
    code = _ID.fullmatch(frame[2])
    wanted = _body(frame[2])
    if code and not text.endswith(frame[1] + " " + code[0]):
        return nlp.EMPTY
    if not code and len(wanted) < 2:
        return nlp.EMPTY
    matches = []
    for a in assets:
        if a["kind"] != kind:
            continue
        for i, p in enumerate(a["parts"]):
            if p.get("role") == "row":
                continue
            label, _, title = p["quote"].lower().partition(": ")
            printed = label.removesuffix(" (continued)").removeprefix(kind + " ")
            if code:
                if i or printed != code[0]:
                    continue
                captions = [part for part in a["parts"] if part.get("role") != "row"]
                for part in captions[1:]:
                    if (part.get("role") != "continuation" or
                            not part["quote"].lower().startswith(label + " (continued): ")):
                        return nlp.EMPTY
                support = tuple(part["id"] for part in captions)
            else:
                # A more specific title or a matching continuation can
                # veto uniqueness but cannot supply the whole-title proof.
                words = _body(title.removesuffix("."))
                if not _contains(title, wanted):
                    continue
                if i or words != wanted:
                    return nlp.EMPTY
                support = (p["id"],)
            if p.get("role", "caption") != "caption" or not title or label != kind + " " + printed:
                return nlp.EMPTY
            matches.append(selection.Pick(a["key"], support, terminal_kind=kind))
    return _choice(matches, owners)


_TIME = re.compile(r"at (?:noon|midnight|sunrise|sunset|dawn|dusk)|"
                   r"on (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?: morning| afternoon| evening)?")


def _clause(text: str) -> tuple[str, ...]:
    return tuple(nlp.singular(w) for w in _body(text))


_LANDMARKS = frozenset("gate door doorway entrance exit hall desk counter platform station stop pier".split())


def _passage(text: str, assets: list[dict], owners: set[str]) -> tuple[str, list]:
    """One complete clause must identify both the event and the requested slot."""
    frame = re.fullmatch(r"(when|where) (?:does|do i|do|should i|can i) (.+)", text)
    if not frame:
        return nlp.EMPTY
    wanted = _clause(frame[2])
    if len(wanted) < 2:
        return nlp.EMPTY
    matches = []
    boundary = next((i for i, w in enumerate(wanted) if w in ("on", "before", "after")), len(wanted))
    # Articles are incidental for finding possible competitors only.
    event = set(wanted[:boundary]) - {"a", "an", "the"}
    if len(event) < 2:
        return nlp.EMPTY
    for a in assets:
        if a["kind"] != "text":
            continue
        for p in a["parts"]:
            line = p["quote"].lower().removesuffix(".")
            # Veto plausible rivals without parsing their values. Numbers,
            # punctuation and unfamiliar time/place terms may intervene.
            tokens = {nlp.singular(w) for w in re.findall("[a-z]+", line)}
            if not event <= tokens:
                continue
            words = _clause(line)
            gap = len(words) - len(wanted)
            if gap <= 0 or {"if", "never", "unless", "no", "only", "or", "and"} & set(words):
                return nlp.EMPTY
            for i in range(2, len(wanted)+1):
                if i < len(wanted) and wanted[i] not in ("on", "before", "after"):
                    continue
                if words[:i] + words[i+gap:] != wanted:
                    continue
                slot = words[i:i+gap]
                place = (len(slot) == 4 and slot[0] in ("at", "in", "beside", "inside", "outside")
                         and slot[1] == "the" and slot[2] in intent.DIRECTIONS and slot[3] in _LANDMARKS)
                if (_TIME.fullmatch(" ".join(slot)) if frame[1] == "when" else place):
                    matches.append(selection.Pick(a["key"], (p["id"],), detail=True))
                    break
            else:
                return nlp.EMPTY
    return _choice(matches, owners) if len(matches) == 1 else nlp.EMPTY


def _guard_names(text: str, assets: list[dict], owners: set[str], prior: tuple) -> tuple:
    """An exact internal key need not be a unique printed heading."""
    keys = [(p if isinstance(p, str) else p.key).lower() for p in prior[1]]
    groups = {}
    for a in assets:
        if a["kind"] != "definition":
            continue
        heading = _HEADING.fullmatch(a["parts"][0]["quote"].lower())
        if not heading or heading[1] not in text or not nlp.literal(text, heading[1]):
            continue
        if _ARTICLE.match(heading[1]) and any(
                k != a["key"].lower() and nlp.literal(heading[1], k) for k in keys):
            return nlp.EMPTY
        groups.setdefault(heading[1], []).append(a)
    for title, group in groups.items():
        named = {a["key"].lower() for a in group}
        if title in keys and title not in named:
            return nlp.EMPTY
        if len(group) < 2 or named.isdisjoint(keys):
            continue
        # Never infer the meaning of a qualifier, compound or route.
        # Named document definitions are handled separately by _definitions.
        subject = intent.NAV_VERB.sub("", text).removeprefix("what is ")
        if subject != title:
            scope = re.fullmatch(r"(.+) (?:from|in|within) (?:the )?([a-z0-9-]+)", subject)
            if scope and scope[1] == title:
                scoped = [a["key"].lower() for a in group if a["document"].lower() == scope[2]]
                if len(scoped) == 1 and scoped == keys:
                    continue
            return nlp.EMPTY
        return _choice([selection.Pick(a["key"], tuple(p["id"] for p in a["parts"]))
                        for a in group], owners)
    return prior


def select(question: str, assets: list[dict], ranked: list[str]) -> tuple[str, list]:
    """Input must be a complete, already authorized snapshot of one member."""
    inventory = nlp.Inventory(assets)
    owners = set(list(dict.fromkeys(ranked))[:evidence.LIMIT])
    if not owners or not owners <= inventory.by_key.keys() or not permitted(question, inventory=inventory):
        return nlp.EMPTY
    text = _unframe(question)
    # A shorter key may be embedded in a longer printed title.
    subject = intent.NAV_VERB.sub("", text)
    restricted = (_SOURCE.fullmatch(subject) or subject.endswith(" entry")
                  or re.search(r"\b(?:definitions?|meaning) (?:of|for) ", subject)
                  or re.fullmatch(r"what(?:'s| is) (?:(?:the|an?) .+|.+ for)", subject)
                  or (subject.startswith(("what does ", "when ", "where "))
                      and not nlp.REDIRECT.search(subject) and not subject.startswith("where is ")))
    if not restricted:
        prior = selection.select(question, assets, ranked, keep_matches=True)
        if prior[0] != "abstained":
            if (_relation(question.lower()) or _LISTED.fullmatch(text)) and any(
                    not isinstance(p, selection.Pick) or not p.detail for p in prior[1]):
                return nlp.EMPTY
            return _guard_names(text, assets, owners, prior)
    status, picks = (_definitions(subject, assets, owners) or _caption(text, assets, owners)
                     or _passage(text, assets, owners))
    if not picks or not selection.within_budget([inventory.by_key[p.key] for p in picks]):
        return nlp.EMPTY
    return status, picks
