"""R50–R52. Local-only selector over the active Card 6d projection. No model or I/O setup."""
from dataclasses import dataclass, field
from itertools import islice
import re

from neat import evidence, intent, nlp, plan
from neat.core import require


def _rank(target: plan.Target, inv: nlp.Inventory, windows: list, score, expanded: bool):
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
        original.setdefault(key, evidence.Candidate(key, part, passage, 0, 0.))
    best, votes = {}, {}
    for i, value in ranks:
        key, part, passage = windows[i]
        if key not in best:
            overlap = len(nlp.concepts(target.text) & nlp.concepts(passage.lower()))
            best[key] = evidence.Candidate(key, part, passage, overlap, scores[i] if scores else 0.)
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


def retrieve(question: str, assets: list[dict], score, expanded: bool) -> evidence.Pool:
    require(1 <= len(assets) <= 128)
    owners = set(re.findall(r"([a-z0-9-]+)['’]s\b", question.lower()))
    inv = nlp.Inventory(assets, owners)
    targets = plan.parse(question, inv)
    windows = list(islice(evidence.passages(assets), evidence.RERANK + 1))
    if not targets or len(windows) > evidence.RERANK:
        return evidence.Pool(targets, inv, (), bool(targets))
    ranked = [_rank(t, inv, windows, score, expanded) for t in targets]
    picks = {}
    for i in range(evidence.LIMIT):
        for choices, _ in ranked:
            if i < len(choices) and len(picks) < evidence.LIMIT:
                picks.setdefault(choices[i].key, choices[i])
    overflow = any(choices and not t.keys and any(
        c.key not in picks and votes.get(c.key) == votes.get(choices[0].key)
        for c in choices) for t, (choices, votes) in zip(targets, ranked, strict=True))
    return evidence.Pool(targets, inv, tuple(picks.values()), overflow)


def _caption_or_reference(t: plan.Target, pool: evidence.Pool, semantic: bool):
    """Check one literal caption. Document roles attach to their side of a printed edge."""
    text = t.text
    edge = nlp.REDIRECT.search(text)
    if t.keys or t.identifiers or not (edge or intent.CAPTION.search(text)):
        return None
    if (t.excluded_text or t.values or t.units or t.properties or nlp.BLOCK.search(text)
            or intent.VISUAL_QUESTION.search(text) or nlp.JOIN.search(text)
            or nlp.words(text) & {"or", "both", "continuation", "continued", "two"}):
        return nlp.EMPTY
    inv = pool.inventory
    left, right = (text[:edge.start()], text[edge.end():]) if edge else ("", text)
    sources = {d for d in inv.docs if nlp.literal(left, d)}
    destinations = {d for d in inv.docs if nlp.literal(right, d)}
    # Never discard unmatched restrictions on the requesting entry.
    framing = nlp.FUNCTION | {"entry", "term", "reference", "definition", "document", "which"}
    if nlp.words(intent.NAV_VERB.sub("", left)) - sources - framing:
        return nlp.EMPTY
    content = nlp.words(intent.NAV_VERB.sub("", right.strip()))
    words = content - destinations - intent.NAV_WORDS - nlp.MODES.keys() - {
        "a", "an", "has", "mentions", "contains", "includes", "titled", "verbatim"}
    wanted = {nlp.singular(w) for w in words}
    if not wanted:
        return nlp.EMPTY
    matches = []
    for key, chain in inv.chains.items():
        start, end = chain[0], chain[-1]
        if bool(edge) != (len(chain) > 1) or end["kind"] not in ("figure", "image"):
            continue
        if sources - {start.get("document")} or destinations - {end.get("document")}:
            continue
        if set(t.modalities) - {end["kind"]}:
            continue
        if any(wanted <= {nlp.singular(w) for w in nlp.words(p["quote"].partition(":")[2])}
               for p in end["parts"]):
            matches.append(key)
    if not matches or len(matches) > 3 or not set(matches) <= {c.key for c in pool.choices}:
        return nlp.EMPTY
    if len(matches) > 1:
        return "ambiguous", sorted(matches)
    return "candidates", [(matches[0], "hybrid" if semantic else "lexical")]


def decide(question, pool, ranker):
    if not pool.targets or not pool.choices or pool.overflow:
        return nlp.EMPTY
    if len(pool.targets) == 1:
        checked = _caption_or_reference(pool.targets[0], pool, ranker is not None)
        if checked is not None:
            return checked
    # A named entry and a literal value still need the incumbent's typed
    # endpoint, same-row, navigation and compound checks.
    return evidence.decide(question, pool, ranker)


@dataclass
class Probe:
    """One trusted, single-request probe. No access to cases, answers, graph or store."""
    mode: str
    pool: evidence.Pool | None = field(init=False, default=None)
    decision: tuple | None = field(init=False, default=None)

    def __call__(self, question: str, assets: list[dict], ranker):
        require(self.pool is None and self.mode in ("incumbent", "direct", "expanded"))
        if self.mode == "incumbent":
            self.pool = evidence.retrieve(question, assets, ranker)
            self.decision = evidence.decide(question, self.pool, ranker)
        else:
            self.pool = retrieve(question, assets, ranker, self.mode == "expanded")
            self.decision = decide(question, self.pool, ranker)
        return self.pool, self.decision
