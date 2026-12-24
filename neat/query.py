"""Evidence retrieval through the native graph. Candidate scores never become claims."""
import math
import re
from urllib.parse import urlencode

from . import discovery, facets
from . import evidence as selection
from .core import grants, identify, load, require, shape


def current(rt, subject, source=False):
    head = rt.store.read("HEAD#" + rt.scope)
    shape(head, "scope build edition generation access ticket")
    require(head["scope"] == rt.scope)
    require(head["ticket"] == identify("ticket", {k: v for k, v in head.items() if k != "ticket"}))
    policy = grants(head["access"])
    require(subject in policy["source" if source else "read"])
    return head


def authorized_path(rt, head, subject, index, key):
    table = {a["key"]: a for a in index["assets"]}
    path = rt.graph.resolve(rt.scope, head["build"], head["edition"], head["ticket"], subject, key)
    require(1 <= len(path) <= 3)
    chain = []
    for i, node in enumerate(path):
        require(key in table)
        asset = table[key]
        via = "SEE_ALSO" if asset["kind"] == "definition" else "REFERENCES"
        require(node == dict(id=asset["id"], via=via if i else "DIRECT",
                             evidence=[p["id"] for p in asset["parts"]]))
        chain.append(asset)
        key = asset.get("see")
    require(key is None)
    return path, chain


def snapshot(rt, head):
    index, raw = load(rt.store, rt.scope, head["build"])
    require(index["edition"] == head["edition"])
    return index, raw


def _link(head, part):
    params = {k: head[k] for k in ("edition", "generation", "build")}
    if "document" in part:
        params["document"] = part["document"]
    page = part["page"]
    return f"/pilot/v1/source/{part['id']}?{urlencode(params)}&page={page}#page={page}"


def _candidate_keys(ranker, term, assets):
    # A partial identifier never falls through to a fuzzy identifier guess.
    if re.fullmatch(r"[a-z]+[0-9]+", term):
        family = sorted(a["key"] for a in assets
                        if re.fullmatch(re.escape(term) + r"[a-z]", a["key"].lower()))
        return ("ambiguous", family) if len(family) > 1 else ("abstained", [])
    if re.search(r"\d|\b(?:interpret|explain|why|how|mean|means|meaning|describe)\b", term):
        return "abstained", []
    quotes = [" ".join(p["quote"] for p in a["parts"]) for a in assets]
    tokens = set(re.findall("[a-z]+", term)) - {"what", "where", "is", "the", "of", "a", "in"}
    if not tokens:
        return "abstained", []
    if ranker:
        scores = ranker(term, quotes)
        require(len(scores) == len(assets) and all(math.isfinite(x) for x in scores))
        ranks = [(s, a["key"]) for a, s in zip(assets, scores) if s >= 0.8]
    else:
        ranks = [(len(tokens), a["key"]) for a, q in zip(assets, quotes)
                 if tokens <= set(re.findall("[a-z]+", q.lower()))]
    keys = [k for _, k in sorted(ranks, key=lambda item: (-item[0], item[1]))[:3]]
    return ("candidates", keys) if keys else ("abstained", [])


def _local_selection(rt, question, assets, ranker):
    """R51. Accept only bounded projected choices from a trusted local test harness."""
    from copy import deepcopy
    from .store import LocalStore

    require(isinstance(rt.store, LocalStore) and rt.proposal is None)
    pool, (status, hits) = rt.test_selector(question, deepcopy(assets), ranker)
    require(isinstance(pool, selection.Pool) and pool.inventory.assets == assets)
    require(len(pool.choices) <= selection.LIMIT and len(pool.targets) <= 3)
    allowed = {c.key for c in pool.choices}
    require(len(allowed) == len(pool.choices))
    windows = set(selection.passages(assets))
    require(all(type(c.part) is int and (c.key, c.part, c.passage) in windows for c in pool.choices))
    require(type(hits) is list)
    if status == "abstained":
        require(not hits)
    else:
        require(pool.targets and not pool.overflow and 1 <= len(hits) <= 3)
        if status == "ambiguous":
            require(len(hits) >= 2 and len(set(hits)) == len(hits) and set(hits) <= allowed)
        else:
            require(all(type(h) is tuple and len(h) == 2 and h[0] in allowed
                        and h[1] in ("reference", "lexical", "semantic", "hybrid") for h in hits))
            require(len({k for k, _ in hits}) == len(hits))
            require(status == ("sources" if all(b == "reference" for _, b in hits) else "candidates"))
    return status, hits


def lookup(rt, subject, body, *, trace=None):
    """Optional local diagnostics contain only counts and fixed status words."""
    if trace is not None:
        trace.clear()
        trace["stage"] = "authorization"
    head = current(rt, subject)
    require(rt.selector in ("v1", "v2", "v3", "evidence_first"))
    if rt.selector == "evidence_first":
        require(rt.expand and not rt.previous and rt.test_selector is None and rt.proposal is None)
    for k in ("generation", "edition"):
        require(body.get(k, head[k]) == head[k])
    index, _ = snapshot(rt, head)
    require(current(rt, subject) == head)

    aliases = {}
    if rt.semantic_revision is not None:
        require(rt.selector == "evidence_first")
        from . import semantic
        aliases = semantic.active(rt, head, index)

    def check_grants():
        require(current(rt, subject) == head)
        if rt.semantic_revision is not None:
            require(semantic.active(rt, head, index) == aliases)
            require(current(rt, subject) == head)

    def scoped_ranker(term, quotes):
        check_grants()
        scores = rt.ranker(term, quotes)
        check_grants()
        return scores

    ranker = scoped_ranker if rt.ranker else None
    question = " ".join(body["question"].lower().split()).rstrip("?")
    # Only a proposed literal that consumes the entire lookup may select a seed.
    # A malformed proposal or an unavailable model uses the deterministic grammar.
    proposal = rt.proposal(body["question"]) if rt.proposal else {}
    literal = proposal.get("term")
    if (proposal.get("status") == "validated" and proposal.get("intent") == "lookup"
            and isinstance(literal, str) and question == "what is " + literal):
        term = literal
    else:
        term = re.sub(r"^(?:what is |show |find |open |look up )", "", question)
    prefix = re.match(r"^(figure|table|image) ", term)
    if prefix:
        term = term[prefix.end():]
    if rt.proposal:
        require(current(rt, subject) == head)
    assets = index["assets"]
    if trace is not None:
        trace.update(stage="selection", inventory=len(assets), paths=[])
    by_name = {a["key"].lower(): a for a in assets}
    status, seeds = "abstained", []
    if term in by_name:
        asset = by_name[term]
        if not prefix or asset["kind"] == prefix[1]:
            status, seeds = "verified", [(asset["key"], "exact")]
    elif rt.selector == "evidence_first":
        text = body["question"]
        pool = selection.window_pool(text, assets, ranker, aliases=aliases)
        decision = selection.grounded(pool, ranker is not None)
        status, seeds, proofs = decision
        if trace is not None:
            trace.update(targets=len(pool.targets), shortlist=len(pool.choices), witnesses=len(proofs))
        if seeds:
            index, _ = snapshot(rt, head)
            require(index["assets"] == assets and current(rt, subject) == head)
            check_grants()
            selection.recheck(text, index["assets"], pool, ranker is not None, decision, aliases=aliases)
    elif rt.expand:
        mode = "v1" if rt.previous else rt.selector
        selectors = {"v1": discovery, "v2": facets, "v3": selection}
        require(mode in selectors)
        # Preserve punctuation for scoped exclusions. Legacy comparators use
        # the original normalization and unchanged tokenization.
        text = body["question"] if mode == "v3" else question
        options = {"trace": trace} if mode == "v3" and trace is not None else {}
        if mode == "v3" and rt.test_selector is not None:
            status, seeds = _local_selection(rt, text, assets, ranker)
        else:
            status, seeds = selectors[mode].select(text, assets, ranker, **options)
    else:
        # R16 comparator retains the original key-only result for non-exact hits.
        if prefix:
            assets = [a for a in assets if a["kind"] == prefix[1]]
        status, seeds = _candidate_keys(ranker, term, assets)
    require(current(rt, subject) == head)
    if trace is not None:
        trace.update(stage="path", decision=status, seeds=len(seeds))
    result = {"status": "abstained"}
    if seeds and (status == "ambiguous" or (not rt.expand and status != "verified")):
        for key in seeds:
            path, _ = authorized_path(rt, head, subject, index, key)
            if trace is not None:
                trace["paths"].append(len(path))
        result = dict(status=status, candidates=seeds)
    elif seeds and (rt.follow or all("see" not in by_name[k.lower()] for k, _ in seeds)):
        # Reopen original bytes, the pinned manifest and its completed extraction
        # after ranking. Only stable lookup keys cross the scoring boundary.
        reopened, _ = snapshot(rt, head)
        require(reopened == index and current(rt, subject) == head)
        hits, evidence = [], {}
        for key, basis in seeds:
            require(current(rt, subject) == head)
            path, chain = authorized_path(rt, head, subject, reopened, key)
            if trace is not None:
                trace["paths"].append(len(path))
            hits.append(dict(seed=key, basis=basis, path=path,
                             relevance="lookup" if basis in ("exact", "reference") else "related"))
            for a in chain:
                for part in a["parts"]:
                    item = dict(part, asset=a["key"], kind=a["kind"])
                    if subject in head["access"]["source"]:
                        item["link"] = _link(head, part)
                    evidence[part["id"]] = item
        result = dict(status=status, scope=rt.scope, edition=head["edition"],
                      build=head["build"], generation=head["generation"],
                      candidates=[h["seed"] for h in hits], evidence=list(evidence.values()),
                      view="original_page_only")
        pins = ("version", "sha256")
        if "sources" in reopened:
            docs = sorted({p["document"] for p in evidence.values()})
            result["sources"] = {d: {k: reopened["sources"][d][k] for k in pins} for d in docs}
        else:
            result["source"] = {k: reopened["source"][k] for k in pins}
        if status == "verified":
            result["path"] = hits[0]["path"]
        else:
            result["hits"] = hits
    if trace is not None:
        trace["stage"] = "response"
    check_grants()
    if trace is not None:
        trace.update(stage="done", status=result["status"], evidence=len(result.get("evidence", [])))
    return result


def reopen(rt, subject, eid, params):
    head = current(rt, subject, source=True)
    require(all(params[k] == str(head[k]) for k in ("edition", "generation", "build")))
    index, raw = snapshot(rt, head)
    bundle = "sources" in index
    shape(params, "edition generation build page" + (" document" if bundle else ""))
    found = [(a, p) for a in index["assets"] for p in a["parts"] if p["id"] == eid]
    require(len(found) == 1)
    asset, part = found[0]
    require(params["page"] == str(part["page"]))
    if bundle:
        require(params["document"] == asset["document"] == part["document"])
        raw = raw[part["document"]]
    authorized_path(rt, head, subject, index, asset["key"])
    require(current(rt, subject, source=True) == head)
    return raw, head
