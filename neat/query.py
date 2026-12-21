"""Exact retrieval through the native graph. Candidate scores never become claims."""
import math
import re
from urllib.parse import urlencode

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
    page = part["page"]
    return f"/pilot/v1/source/{part['id']}?{urlencode(params)}&page={page}#page={page}"


def _candidate_keys(rt, term, assets):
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
    if rt.ranker:
        scores = rt.ranker(term, quotes)
        require(len(scores) == len(assets) and all(math.isfinite(x) for x in scores))
        ranks = [(s, a["key"]) for a, s in zip(assets, scores) if s >= 0.8]
    else:
        ranks = [(len(tokens), a["key"]) for a, q in zip(assets, quotes)
                 if tokens <= set(re.findall("[a-z]+", q.lower()))]
    keys = [k for _, k in sorted(ranks, key=lambda item: (-item[0], item[1]))[:3]]
    return ("candidates", keys) if keys else ("abstained", [])


def lookup(rt, subject, body):
    head = current(rt, subject)
    for k in ("generation", "edition"):
        require(body.get(k, head[k]) == head[k])
    index, _ = snapshot(rt, head)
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
    assets = index["assets"]
    by_name = {a["key"].lower(): a for a in assets}
    result = {"status": "abstained"}
    if term in by_name:
        asset = by_name[term]
        if (not prefix or asset["kind"] == prefix[1]) and (rt.follow or "see" not in asset):
            path, chain = authorized_path(rt, head, subject, index, asset["key"])
            evidence = []
            for a in chain:
                for part in a["parts"]:
                    item = dict(part, asset=a["key"], kind=a["kind"])
                    if subject in head["access"]["source"]:
                        item["link"] = _link(head, part)
                    evidence.append(item)
            result = dict(status="verified", scope=rt.scope, edition=head["edition"],
                          build=head["build"], generation=head["generation"],
                          source={k: index["source"][k] for k in ("version", "sha256")},
                          candidates=[asset["key"]], path=path, evidence=evidence,
                          view="original_page_only")
    else:
        if prefix:
            assets = [a for a in assets if a["kind"] == prefix[1]]
        status, keys = _candidate_keys(rt, term, assets)
        if keys:
            for key in keys:
                authorized_path(rt, head, subject, index, key)
            result = dict(status=status, candidates=keys)
    require(current(rt, subject) == head)
    return result


def reopen(rt, subject, eid, params):
    head = current(rt, subject, source=True)
    shape(params, "edition generation build page")
    require(all(params[k] == str(head[k]) for k in ("edition", "generation", "build")))
    index, raw = snapshot(rt, head)
    found = [(a, p) for a in index["assets"] for p in a["parts"] if p["id"] == eid]
    require(len(found) == 1)
    asset, part = found[0]
    require(params["page"] == str(part["page"]))
    authorized_path(rt, head, subject, index, asset["key"])
    require(current(rt, subject, source=True) == head)
    return raw, head
