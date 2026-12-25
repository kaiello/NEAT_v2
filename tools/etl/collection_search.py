"""R07/R13/R15/R17. Bounded, edition-aware queries on authorized local tickets."""
from copy import copy
from dataclasses import asdict
import re

from neat import core, intent, nlp, plan as facets
from neat.core import require
from tools.grounded import printed, scope
from tools.indexed import normalized, reader, selection
from . import editions, source_blocks, volumes

_PIN = re.compile(r"(.+) in ([a-z][a-z0-9-]{0,47}) ([a-z][a-z0-9-]{0,47}) ([A-Za-z0-9][A-Za-z0-9._+-]{0,127})$")
_FOLLOW = re.compile(r"(?:what|where) does ([a-z0-9][a-z0-9._-]{0,79}) (?:refer|link|point|lead) to", re.I)
_COMMAND = re.compile(r"\s+and\s+(?=(?:please |show |find |open |look up |which |where |what ))", re.I)
_EMPTY = {"status": "abstained"}


class _Member(normalized.Adapter):
    """Indexed Search only. The projection verifier checks the guarded block stream."""
    def snapshot(self, who):
        return self._project(who)


def _no_inline(*args):
    raise ValueError("use the authorized collection locator")


def _bind(live, who, check, record, plan, mid):
    check(mid)
    member, seal = plan.members[mid], record["seals"][mid]
    engine = copy(live.engines[mid])  # Bind checks to this session without touching another reader.
    expected = editions._ticket(live.head, mid, member, seal)
    require(engine.read_only and engine.head == expected and not engine.edges)

    def current(subject):
        require(subject == who)
        check(mid)
        return expected

    def verify(doc):
        require(core.canonical(doc) == member.raw)
        source_blocks.check(live.store, member.ref, member.size, record["receipts"][mid], lambda: check(mid))
        return True

    engine.current = current
    adapter = _Member(engine, mid, lambda: volumes.check(live.store, mid, seal), verify, _no_inline, volume=True)
    return reader.Reader(adapter, clarification="v1")


def _lookup(live, who, check, record, plan, mid, question):
    api = _bind(live, who, check, record, plan, mid)
    expected = api.adapter.engine.head
    result = api.lookup(who, dict(question=question, edition=expected["edition"], generation=expected["generation"]))
    check(mid)
    return result


def _address(m):
    name, = m.index["sources"]
    return name, m.index["edition"], m.ref["version"]


def _unresolved(text, inventory):
    """A member abstention can mean a ranking miss or too many matches.

    Only veto with the eligible inventory. It cannot nominate a new owner.
    """
    text = " ".join(text.lower().split())
    if (inventory.mentions(text) or inventory.family(text)
            or any(k in inventory.prefix for k in nlp.CODE.findall(text))):
        return True
    text = intent.PAIR.sub(lambda m: m[0].replace("2 ", "both "), text)
    owners = list(inventory.by_key)
    return any(selection._matches(target, inventory, owners) for target in facets.parse(text, inventory))


def _clause(live, session, text, single):
    who, check, record, plan = session
    pin = _PIN.fullmatch(text)
    if pin:
        text = pin[1]
    if text.rstrip().endswith((".", "!", "?")) or re.search(r"\bin\b", text, re.I):
        return [], False
    edge = _FOLLOW.fullmatch(text)
    if edge and single:
        text = edge[1]
    elif edge or nlp.REDIRECT.search(text.lower()):
        return [], False

    # Grant filtering and optional exact source restriction precede both native lanes.
    permitted, restricted = [], set()
    for mid, member in plan.members.items():
        address = _address(member)
        if pin and address != pin.groups()[1:]:
            continue
        grant = live.head["access"][mid]
        if who not in grant["read"] or who not in grant["source"]:
            require(not pin)
            restricted.add(address[0])
            continue
        check(mid)
        permitted.append(mid)

    matches = []
    for mid in permitted:
        result = _lookup(live, who, check, record, plan, mid, text)
        if result["status"] == "abstained":
            if _unresolved(text, live.engines[mid].inventory):
                return [], False
            continue
        member = plan.members[mid]
        address = _address(member)
        require(address[0] not in restricted)  # No promotion because a sibling edition is hidden.
        if result["status"] == "ambiguous":
            by_id = {a["id"]: a["key"] for a in member.index["assets"]}
            matches.extend((editions.Target(*address, by_id[o["id"]]), ()) for o in result["options"])
        else:
            require(result["status"] in ("sources", "verified"))
            if len(result["candidates"]) != 1:
                return [], False
            key, = result["candidates"]
            if edge and key.lower() != text.lower():
                return [], False
            matches.append((editions.Target(*address, key), {row["id"]: row["role"] for row in result["evidence"]}))
        if len(matches) > 3:
            return [], False
    return matches, bool(edge)


def ask(client, question: str) -> dict:
    session = client._begin()
    _, check, _, plan = session
    if type(question) is not str or not question.isprintable() or not 0 < len(question) <= 240:
        return dict(_EMPTY)
    clauses = _COMMAND.split(question.strip().removesuffix("?"))
    if not 1 <= len(clauses) <= 3 or any(not q or re.search(r"\band\b", q, re.I) for q in clauses):
        return dict(_EMPTY)
    selected = []
    destination = None
    for clause in clauses:
        hits, follow = _clause(client.live, session, clause, len(clauses) == 1)
        if len(hits) != 1:
            if len(clauses) == 1 and 2 <= len(hits) <= 3 and not follow:
                for target, _ in hits:
                    check(plan.assets[target][0])
                return dict(status="ambiguous", clarification=True,
                            prompt="Please specify the document, edition, version and key.",
                            options=[asdict(t) for t, _ in hits])
            return dict(_EMPTY)
        (origin, roles), = hits
        if follow or origin in plan.links:
            destination = scope.destination(plan, check, origin)
            if not destination:
                return dict(_EMPTY)
            if not follow:
                # Preserve an explicit page request in this route's mixed
                # navigation grammar. Never claim the pointer defines a term.
                pin = _PIN.fullmatch(clause)
                text = (pin[1] if pin else clause).lower()
                if not intent.NAV_VERB.match(text) or intent.NAV_VERB.sub("", text) != origin.key.lower():
                    return dict(_EMPTY)
                roles = dict.fromkeys(roles, "navigation")
        elif not printed.terminal(plan.assets[origin][1]):
            return dict(_EMPTY)
        selected.append((origin, roles))
    if len({t for t, _ in selected}) != len(selected):
        return dict(_EMPTY)
    # Reopen all selected originals together. Keep only indexed witnesses and their
    # explicit context. Temporary single-ticket inline links never leave this adapter.
    answered = client.search(dict(targets=[asdict(t) for t, _ in selected], follow=follow))
    if answered["status"] != "verified":
        return answered
    roles = {eid: role for _, support in selected for eid, role in support.items()}
    if follow:
        roles.update(dict.fromkeys(destination.support, "support"))
    rows = [dict(row, part_role=row["role"], role=roles[row["id"]])
            for row in answered["evidence"] if row["id"] in roles]
    require(roles and {r["id"] for r in rows} == roles.keys())
    for t, _ in selected:
        check(plan.assets[t][0])
    return dict(status="sources", evidence=rows)
