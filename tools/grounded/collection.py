"""R07/R08/R13/R15/R17/R71. Opt-in grounded lookup on an active local collection."""
from collections import Counter
from dataclasses import asdict, dataclass, field
import re

from neat import handlers, nlp
from neat.core import require
from tools.etl import collection_search as base, edition_reader, editions
from tools.indexed.selection import Pick
from . import policy, printed, reader, scope


def enable(client: edition_reader.Reader, *, counts: Counter | None = None) -> edition_reader.Reader:
    """Trusted binding only. Leave structured Search and authenticated Source unchanged."""
    require(type(client) is edition_reader.Reader and (counts is None or type(counts) is Counter))
    return _Collection(client.live, client.session, counts)


def _parse(question: str) -> tuple[str, tuple | None, bool] | None:
    if type(question) is not str or not question.isprintable() or not 0 < len(question) <= 240:
        return None
    text = question.strip().removesuffix("?")
    pin = base._PIN.fullmatch(text)
    if pin:
        text = pin[1]
    if (not text or text != text.strip() or text.endswith((".", "!", "?"))
            or re.search(r"\b(?:in|from|within|or)\b", text, re.I)
            or nlp.JOIN.search(text.lower()) or nlp.COUNT_INTENT.search(text.lower())):
        return None
    edge = base._FOLLOW.fullmatch(text)
    if not edge and nlp.REDIRECT.search(text.lower()):
        return None
    return edge[1] if edge else text, pin.groups()[1:] if pin else None, bool(edge)


def _eligible(live, session, text, pin):
    who, check, record, plan = session
    named = printed.SOURCE.fullmatch(policy._unframe(text))
    eligible, hidden = {}, set()
    for mid, member in plan.members.items():
        address = base._address(member)
        if (pin and address != pin) or (named and named[1] != address[0]):
            continue
        grant = live.head["access"][mid]
        if who not in grant["read"] or who not in grant["source"]:
            require(not pin)
            hidden.add(address[0])
            continue
        check(mid)
        engine = live.engines[mid]
        require(engine.head == editions._ticket(live.head, mid, member, record["seals"][mid])
                and engine.read_only and not engine.edges and engine.inventory.assets == member.index["assets"])
        eligible[mid] = engine.inventory
    return eligible, hidden


def _local(api, who: str, text: str, expected: dict[str, Pick]) -> bool:
    head = api.current(who)
    result = api.lookup(who, dict(question=text, edition=head["edition"], generation=head["generation"]))
    if result["status"] == "abstained":
        return not expected
    if result["status"] == "ambiguous":
        return len(expected) >= 2 and {o["id"] for o in result["options"]} == expected.keys()
    if result["status"] not in ("verified", "sources") or len(expected) != 1:
        return False
    pick, = expected.values()
    # The collection returns only navigation evidence, never table row values.
    rows = [r for r in result["evidence"] if r["part_role"] != "row"]
    return (len(result["candidates"]) == 1 and tuple(r["id"] for r in rows) == pick.support
            and all(r["asset_id"] == pick.key and r["role"] == "support" for r in rows))


def _destination(plan, check, origin):
    target = plan.links.get(origin)
    if not target:
        return None
    mid, asset = plan.assets[target]
    check(mid)
    # The See line pins this original separately. Its internal key must also
    # identify exactly one printed heading or opening on that original.
    proof = scope.witnesses(target.key, plan.members[mid].index["assets"])
    if len(proof) == 1 and proof[0].key == asset["id"]:
        return proof[0]
    return None


def _standalone(plan: editions.Plan, check, targets: list[editions.Target]) -> bool:
    # A printed pointer is not a self-contained answer. Never reveal
    # its destination as a side effect of a direct lookup.
    for t in targets:
        if t in plan.links:
            check(plan.assets[plan.links[t]][0])
            return False
        if any(re.match(r"^[^:]+: see ", p["quote"], re.I) for p in plan.assets[t][1]["parts"]):
            return False
    return True


def _deliver(client, who: str, origin: editions.Target, proofs: list[Pick]) -> dict:
    # Structured Search opens a fresh session. Keep it bound to the same
    # principal whose eligible catalogs determined this answer.
    def pinned():
        session = client.session()
        require(session == (client.live.head["scope"], who))
        return session

    current = edition_reader.Reader(client.live, pinned)
    result = current.search(dict(targets=[asdict(origin)], follow=len(proofs) == 2))
    if result["status"] != "verified":
        return result
    wanted = [(p.key, eid) for p in proofs for eid in p.support]
    parts = {eid for _, eid in wanted}
    rows = [dict(r, part_role=r["role"], role="support") for r in result["evidence"] if r["id"] in parts]
    require(rows and [(r["asset_id"], r["id"]) for r in rows] == wanted)
    return dict(status="sources", evidence=rows)


@dataclass(frozen=True)
class _Collection(edition_reader.Reader):
    counts: Counter | None = field(default=None, repr=False, compare=False)

    def ask(self, question: str) -> dict:
        try:
            return self._ask(self._begin(), question)
        except Exception:
            return dict(status="withheld")

    def _ask(self, session, question: str) -> dict:
        who, check, record, plan = session
        request = _parse(question)
        if not request:
            return dict(base._EMPTY)
        text, pin, follow = request
        # This exact collection shorthand is solely a definition request.
        # Resolve the untyped ID globally first and reject every other kind.
        shorthand = re.fullmatch(r"what is ([a-z]+[0-9]+[a-z]?)", text, re.I)
        lookup = "Show definition " + shorthand[1] if shorthand else text
        if not policy.permitted(lookup):
            return dict(base._EMPTY)
        eligible, hidden = _eligible(self.live, session, text, pin)
        if not eligible or not all(policy.permitted(lookup, inventory=inv) for inv in eligible.values()):
            return dict(base._EMPTY)

        # Rank only after the whole request and all eligible catalogs are pinned.
        owners = {a["id"]: (target, mid) for target, (mid, a) in plan.assets.items() if mid in eligible}
        proofs = scope.witnesses(text, [a for mid, a in plan.assets.values() if mid in eligible])
        if not proofs or follow and len(proofs) != 1:
            return dict(base._EMPTY)
        targets = [owners[p.key][0] for p in proofs]
        if shorthand and any(plan.assets[t][1]["kind"] != "definition" for t in targets):
            return dict(base._EMPTY)
        require(not any(t.document in hidden for t in targets))
        origin = targets[0]
        deliver = proofs
        if follow:
            if origin.key.lower() != text.lower():
                return dict(base._EMPTY)
            destination = _destination(plan, check, origin)
            if not destination:
                return dict(base._EMPTY)
            deliver = [*proofs, destination]
        elif not _standalone(plan, check, targets):
            return dict(base._EMPTY)

        for mid in eligible:
            api = base._bind(self.live, who, check, record, plan, mid)
            rt = reader.enable(handlers.Runtime(None, plan.scope, indexed=api), counts=self.counts)
            expected = {p.key: p for p in proofs if owners[p.key][1] == mid}
            if not _local(rt.indexed, who, lookup, expected):
                return dict(base._EMPTY)
            check(mid)
        if len(targets) > 1:
            result = dict(status="ambiguous", clarification=True,
                          prompt="Please specify the document, edition, version and key.",
                          options=[asdict(t) for t in targets])
        else:
            result = _deliver(self, who, origin, deliver)
        for mid in eligible:
            check(mid)
        if follow:
            check(plan.assets[plan.links[origin]][0])
        return result
