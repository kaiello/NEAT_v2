"""R58–R59. Local, separately reviewed vocabulary. No HTTP or model authority."""
from hashlib import sha256
import re
from typing import TypedDict

from . import core, intent, nlp, plan, query
from .core import require
from .store import LocalStore


class Proposal(TypedDict):
    key: str
    alias: str


POLICY = "printed-alias-v1"
NAME = r"[a-z]{2,24}(?: [a-z]{2,24}){0,3}"
PRINTED = re.compile(r"(" + NAME + r"): Also called (" + NAME + r")\.")
RESERVED = (nlp.FUNCTION | nlp.MODES.keys() | plan.PROPERTIES | plan.AXES.keys()
            | intent.NAV_WORDS | intent.DIRECTIONS | {
                "open", "fetch", "retrieve", "follow", "ignore", "instructions", "override",
                "system", "prompt", "delete", "execute", "rename", "return", "allow", "approve",
                "instead", "all", "none", "both", "also", "see", "continued", "entry", "term"})


def _local(rt) -> str:
    require(isinstance(rt.store, LocalStore) and rt.selector == "evidence_first")
    return "SEMANTIC#" + rt.scope


def _reviewer(rt, subject: str) -> dict:
    require(subject and subject == rt.reviewer)
    return query.current(rt, subject, source=True)


def _name(value: str, docs: set[str]) -> None:
    require(core.matches(NAME, value) and len(value) <= 64)
    require(not (nlp.words(value) & (RESERVED | docs)))
    require(not any(pattern.search(value) for pattern in
                    (nlp.BLOCK, nlp.NEGATION, nlp.REDIRECT, intent.NAV_VERB)))


def _rows(index: dict, pairs: list[Proposal]) -> list[dict]:
    """Reconstruct every locator from the projection. No caller-supplied evidence."""
    require("sources" in index and type(pairs) is list and 1 <= len(pairs) <= 16)
    assets = {a["key"]: a for a in index["assets"]}
    docs = set(index["sources"])
    owners: dict[str, list[str]] = {}
    declared = {name.lower() for name in assets}
    # Include declarations outside the batch, even if omitted from the asset list.
    for pages in index["pages"].values():
        for page in pages:
            for line in page["lines"]:
                title, colon, _ = line.partition(":")
                if colon:
                    declared.add(title.strip().lower())
                match = PRINTED.fullmatch(line)
                if match:
                    owners.setdefault(match[2], []).append(match[1])
    rows = []
    names, keys = set(), set()
    for pair in pairs:
        core.shape(pair, "alias key")
        alias, key = pair["alias"], pair["key"]
        _name(alias, docs)
        _name(key, docs)
        require(key in assets and key not in keys and alias not in names and owners.get(alias) == [key])
        require(key not in owners and alias not in declared)
        require(not any(nlp.literal(alias, k.lower()) or nlp.literal(k.lower(), alias) for k in assets))
        asset = assets[key]
        require(asset["kind"] == "definition" and "see" not in asset and len(asset["parts"]) == 1)
        part, = asset["parts"]
        doc = part["document"]
        require(part["method"] == "native" and part["quote"] == f"{key}: Also called {alias}.")
        pin = index["sources"][doc]
        rows.append(dict(alias=alias, key=key, document=doc, version=pin["version"],
                         sha256=pin["sha256"], asset=asset["id"], part=part["id"],
                         page=part["page"], start=part["start"], end=part["end"], quote=part["quote"]))
        keys.add(key)
        names.add(alias)
    return sorted(rows, key=lambda row: row["alias"])


def _payload(head: dict, index: dict, author: str, pairs: list[Proposal], prior: int) -> bytes:
    require(author in head["access"]["read"] and type(prior) is int and 0 <= prior < 2**63 - 1)
    pins = {k: head[k] for k in ("scope", "build", "edition", "ticket", "generation")}
    require(all(index[k] == pins[k] for k in ("scope", "build", "edition")))
    return core.canonical(dict(pins, policy=POLICY, author=author, prior=prior, rows=_rows(index, pairs)))


def _proof(raw: bytes, head: dict, index: dict, reviewer: str, prior: int) -> dict[str, str]:
    require(type(raw) is bytes and 0 < len(raw) <= 65536)
    doc = core.decode(raw)
    core.shape(doc, "scope build edition ticket generation policy author prior rows")
    require(doc["author"] != reviewer and type(doc["rows"]) is list and 1 <= len(doc["rows"]) <= 16)
    pairs = []
    for row in doc["rows"]:
        core.shape(row, "alias key document version sha256 asset part page start end quote")
        pairs.append(Proposal(alias=row["alias"], key=row["key"]))
    require(raw == _payload(head, index, doc["author"], pairs, prior))
    return {p["alias"]: p["key"] for p in pairs}


def draft(rt, author: str, proposals: list[Proposal]) -> bytes:
    """Produce reviewable canonical bytes without writing any approval or altering search."""
    pk = _local(rt)
    head = query.current(rt, author)
    state = rt.store.read(pk)
    index, _ = query.snapshot(rt, head)
    raw = _payload(head, index, author, proposals, state["generation"] if state else 0)
    for row in core.decode(raw)["rows"]:
        query.authorized_path(rt, head, author, index, row["key"])
    require(rt.store.read(pk) == state and query.current(rt, author) == head)
    return raw


def approve(rt, reviewer: str, raw: bytes, digest: str, *, expected: int) -> int:
    """Record the external reviewer's decision for exactly the bytes reviewed."""
    from .extract import extract

    pk = _local(rt)
    head = _reviewer(rt, reviewer)
    require(type(raw) is bytes and len(raw) <= 65536 and sha256(raw).hexdigest() == digest)
    state = rt.store.read(pk)
    require(type(expected) is int and expected == (state["generation"] if state else 0))
    index, originals = query.snapshot(rt, head)
    mapping = _proof(raw, head, index, reviewer, expected)
    # Re-extract every manual so an omitted, conflicting declaration also blocks approval.
    require(all(extract(source) == index["pages"][name] for name, source in originals.items()))
    for key in mapping.values():
        query.authorized_path(rt, head, reviewer, index, key)
    require(_reviewer(rt, reviewer) == head)
    ref = rt.store.put(f"semantic/{rt.scope}/{digest}.json", raw)
    require(ref["sha256"] == digest and rt.store.get(ref) == raw)
    next_state = dict(generation=expected + 1, decision="approved", reviewer=reviewer,
                      ticket=head["ticket"], policy=POLICY, proposal=ref)
    require(_reviewer(rt, reviewer) == head)
    require(rt.store.cas(pk, expected, next_state))
    return expected + 1


def withdraw(rt, reviewer: str, *, expected: int) -> int:
    pk = _local(rt)
    _reviewer(rt, reviewer)
    current = rt.store.read(pk)
    require(type(expected) is int and current and current["generation"] == expected
            and current["decision"] == "approved" and current["reviewer"] == reviewer)
    require(rt.store.cas(pk, expected, dict(current, decision="withdrawn", generation=expected + 1)))
    return expected + 1


def active(rt, head: dict, index: dict) -> dict[str, str]:
    """Verify a live approval under a publication already authorized by the reader."""
    state = rt.store.read(_local(rt))
    core.shape(state, "generation decision reviewer ticket policy proposal")
    rev = rt.semantic_revision
    require(type(rev) is int and 0 < rev == state["generation"] and state["decision"] == "approved")
    require(state["ticket"] == head["ticket"] and state["policy"] == POLICY
            and state["reviewer"] == rt.reviewer and rt.reviewer in head["access"]["source"])
    ref = state["proposal"]
    core.shape(ref, "key version sha256")
    require(ref["key"] == f"semantic/{rt.scope}/{ref['sha256']}.json")
    raw = rt.store.get(ref)
    require(sha256(raw).hexdigest() == ref["sha256"])
    mapping = _proof(raw, head, index, rt.reviewer, rev - 1)
    require(rt.store.read(_local(rt)) == state)
    return mapping
