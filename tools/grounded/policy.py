"""R71. Member-local fallback witnesses. Similarity never authorizes support."""
import re

from neat import evidence, intent, nlp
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


def permitted(question: str) -> bool:
    text = " ".join(question.lower().split())
    if _ACTION.search(text):
        return False
    if _VISUAL.search(text) or nlp.CODE.search(text):
        return not re.search(r"\b(?:mean|imply|depict|count|how many .* (?:see|shown|visible))\b", text)
    return True


def _unframe(question: str) -> str:
    text = " ".join(question.lower().replace("’", "'").split()).rstrip("?.!")
    text = re.sub(r"(?:,? please| for me|,? in that order)$", "", text)
    return re.sub(r"^(?:please )?(?:(?:could|would|can) you |i(?:'d| would) like |"
                  r"(?:could|can|may) i see )?(?:please )?(?:(?:tell|give|show) me |remind me )?", "", text)


def _name(text: str) -> str:
    noun = _ARTICLE.sub("", text)
    return noun[1:-1] if len(noun) > 2 and noun[0] in ("'", '"') and noun[-1] == noun[0] else noun


def _body(text: str) -> tuple[str, ...]:
    """Preserve every content word in order, including relational words."""
    if not re.fullmatch("[a-z]+(?: [a-z]+)*", text) or nlp.NEGATION.search(text):
        return ()
    return tuple(_ARTICLE.sub("", text).split())


def _contains(text: str, wanted: tuple) -> bool:
    # Punctuation or extra details may veto uniqueness, never establish support.
    words = tuple(re.findall("[a-z]+", text))
    return bool(wanted) and any(words[i:i+len(wanted)] == wanted for i in range(len(words)))


def _purpose(request: tuple, printed: tuple) -> bool:
    if len(request) < 2:
        return False
    if request == printed:
        return True
    # "container used to store tools" ↔ "container for storing tools".
    for i in range(1, len(request)-2):
        if request[i:i+2] == ("used", "to"):
            verb = request[i+2]
            if len(verb) < 4 or verb.endswith(("ie", "ye", "oe")):
                return False
            gerund = verb.removesuffix("e") + "ing" if not verb.endswith("ee") else verb + "ing"
            return request[:i] + ("for", gerund) + request[i+3:] == printed
    return False


def _choice(matches: list[selection.Pick], owners: set[str], *, family=False) -> tuple[str, list]:
    if not matches or len(matches) > nlp.LIMIT or any(p.key not in owners for p in matches):
        return nlp.EMPTY
    if len(matches) > 1:
        return "ambiguous", sorted(matches, key=lambda p: p.key)
    return nlp.EMPTY if family else ("sources", matches)


def _definitions(text: str, assets: list[dict], owners: set[str]) -> tuple[str, list] | None:
    """A printed headword or a complete one-passage description can identify a definition."""
    inverse = re.fullmatch(
        r"(?:(?:(?:which|what) term means|what do (?:you|they) call|"
        r"(?:what(?:'s| is) (?:the )?|is there a )(?:term|name) for) (.+)"
        r"|what (.+) is called)", text)
    named = re.fullmatch(
        r"(?:(?:what does (?:the term )?(.+) mean)|(?:what(?:'s| is) |which )?(?:the )?"
        r"(?:(?:definitions?|meaning) of |entry for |define |"
        r"how does the (?:handbook|manual|guide|glossary|book) define )(.+)"
        r"|(?:i (?:saw|read|keep seeing|came across) )?['\"](.+?)['\"][.] what does that mean"
        r"|(?:the )?(.+) entry|which (.+) do you mean|what(?:'s| is) (.+))", text)
    if not (named or inverse):
        return None
    definitions = []
    for a in assets:
        if a["kind"] != "definition":
            continue
        quote = a["parts"][0]["quote"].lower()
        heading = re.fullmatch(r"(.+?)(?:[.:] | [–—] )(.+)", quote)
        if heading:
            definitions.append((a, heading[1], heading[2].removesuffix(".")))
    if inverse:
        wanted = _body(inverse[1] or inverse[2])
        if len(wanted) < 2:
            return nlp.EMPTY
        matches = []
        for a, _, body in definitions:
            printed = _body(body)
            if _purpose(wanted, printed):
                if len(a["parts"]) != 1 or body.startswith("see "):
                    return nlp.EMPTY
                matches.append(selection.Pick(a["key"], (a["parts"][0]["id"],), detail=True))
            elif _contains(body, wanted):
                return nlp.EMPTY
        return _choice(matches, owners)
    subject = next(g for g in named.groups() if g)
    names = subject.split(" and ") if "definitions of " in text else [subject]
    if len(names) > nlp.LIMIT:
        return nlp.EMPTY
    picks = []
    for noun in names:
        term = _name(noun)
        matches, family = [], []
        for a, title, _ in definitions:
            if term and term in (title, title.partition(" ")[2]):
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
    code = re.fullmatch(r"(?=[a-z0-9.-]*[0-9])[a-z0-9]+(?:[.-][a-z0-9]+)*", frame[2])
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


def _passage(text: str, assets: list[dict], owners: set[str]) -> tuple[str, list]:
    """Fill one explicit time or place slot in an otherwise complete printed clause."""
    frame = re.fullmatch(r"(when|where) (?:does|do i|do|should i|can i) (.+)", text)
    if not frame:
        return nlp.EMPTY
    wanted = _clause(frame[2])
    if len(wanted) < 2:
        return nlp.EMPTY
    matches = []
    for a in assets:
        if a["kind"] != "text":
            continue
        for p in a["parts"]:
            words = _clause(p["quote"].lower().removesuffix("."))
            if len(words) <= len(wanted) or {"if", "never", "unless", "no", "only", "or", "and"} & set(words):
                continue
            gap = len(words) - len(wanted)
            for i in range(2, len(wanted)+1):
                if i < len(wanted) and wanted[i] not in ("on", "before", "after"):
                    continue
                if words[:i] + words[i+gap:] != wanted:
                    continue
                slot = words[i:i+gap]
                # A preposition alone could equally introduce a time or a manner.
                place = (len(slot) == 4 and slot[0] in ("at", "in", "beside", "inside", "outside")
                         and slot[1] == "the" and slot[2] in intent.DIRECTIONS)
                if (_TIME.fullmatch(" ".join(slot)) if frame[1] == "when" else place):
                    matches.append(selection.Pick(a["key"], (p["id"],), detail=True))
                    break
    if len({p.key for p in matches}) != len(matches):
        return nlp.EMPTY
    return _choice(matches, owners)


def select(question: str, assets: list[dict], ranked: list[str]) -> tuple[str, list]:
    """Input must be a complete, already authorized snapshot of one member."""
    if not permitted(question):
        return nlp.EMPTY
    prior = selection.select(question, assets, ranked, keep_matches=True)
    if prior[0] != "abstained":
        return prior
    owners = set(list(dict.fromkeys(ranked))[:evidence.LIMIT])
    by_key = {a["key"]: a for a in assets}
    if not owners or not owners <= by_key.keys():
        return nlp.EMPTY
    text = _unframe(question)
    status, picks = (_definitions(text, assets, owners) or _caption(text, assets, owners)
                     or _passage(text, assets, owners))
    if not picks or not selection.within_budget([by_key[p.key] for p in picks]):
        return nlp.EMPTY
    return status, picks
