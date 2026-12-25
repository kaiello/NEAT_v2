"""R07/R08/R13/R15/R17/R71. Opt-in grounded lookup on an active local collection."""
from collections import Counter
from dataclasses import asdict, dataclass, field
import re

from neat import handlers, nlp
from neat.core import require
from tools.etl import collection_search as base, edition_reader, editions
from tools.indexed.selection import Pick, polite_command
from . import policy, printed, reader, scope
from .scope import destination as _destination


def enable(client: edition_reader.Reader, *, counts: Counter | None = None) -> edition_reader.Reader:
    """Trusted binding only. Leave structured Search and authenticated Source unchanged."""
    require(type(client) is edition_reader.Reader and (counts is None or type(counts) is Counter))
    return _Collection(client.live, client.session, counts)


def _parse(question: str) -> tuple[str, tuple | None, bool, bool] | None:
    if type(question) is not str or not question.isprintable() or not 0 < len(question) <= 240:
        return None
    text = question.strip().removesuffix("?")
    after_pin = False
    pin = base._PIN.fullmatch(text)
    if pin:
        text = pin[1]
    elif (end := re.search(r",? please$", text, re.I)) and (pin := base._PIN.fullmatch(text[:end.start()])):
        # Exclude only the exact pin. Keep the suffix for the literal veto.
        after_pin = True
        text = pin[1] + end[0]
        if not polite_command(" ".join(text.lower().split())):
            return None
    if (not text or text != text.strip() or text.endswith((".", "!", "?"))
            or re.search(r"\b(?:in|from|within|or)\b", text, re.I)
            or nlp.JOIN.search(text.lower()) or nlp.COUNT_INTENT.search(text.lower())):
        return None
    edge = base._FOLLOW.fullmatch(text)
    if not edge and nlp.REDIRECT.search(text.lower()):
        return None
    return edge[1] if edge else text, pin.groups()[1:] if pin else None, bool(edge), after_pin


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
    role = "navigation" if pick.navigation else "support"
    return (len(result["candidates"]) == 1 and tuple(r["id"] for r in rows) == pick.support
            and all(r["asset_id"] == pick.key and r["role"] == role for r in rows))


def _standalone(plan: editions.Plan, check, targets: list[editions.Target], *, navigation: bool = False) -> bool:
    # A printed pointer is not a self-contained answer. Never reveal
    # its destination as a side effect of a direct lookup.
    for t in targets:
        if t in plan.links:
            check(plan.assets[plan.links[t]][0])
            return False
        mid, asset = plan.assets[t]
        bindings = plan.members[mid].bindings
        if bindings is not None and any(bindings[p["id"]]["kind"] != "native" for p in asset["parts"]):
            return False
        if not printed.terminal(asset, catalog=navigation):
            return False
    return True


def _search(client, who: str, origin: editions.Target, *, follow: bool) -> dict:
    # Structured Search opens a fresh session. Keep it bound to the same
    # principal whose eligible catalogs determined this answer.
    def pinned():
        session = client.session()
        require(session == (client.live.head["scope"], who))
        return session

    current = edition_reader.Reader(client.live, pinned)
    return current.search(dict(targets=[asdict(origin)], follow=follow))


def _page(client, who, plan, mid, page) -> dict:
    # An existing part supplies a verified locator, never an answer or
    # an object match. Equivalent anchors on this sheet open the same bytes.
    anchors = ((p["line"], p["id"], t) for t, (owner, a) in plan.assets.items()
               if owner == mid for p in a["parts"] if p["page"] == page)
    anchor = min(anchors, default=None)
    if not anchor:
        return dict(base._EMPTY)
    _, eid, target = anchor
    result = _search(client, who, target, follow=False)
    if result["status"] != "verified":
        return result
    row, = [r for r in result["evidence"] if r["id"] == eid]
    require((row["page"], row["index"]) == (page, page-1))
    fields = "document edition version sha256 page index label id locator"
    sheet = {k: row[k] for k in fields.split()}
    return dict(status="sources", evidence=[dict(sheet, kind="page", role="navigation")])


def _deliver(client, who: str, origin: editions.Target, proofs: list[Pick]) -> dict:
    navigation = proofs[0].navigation
    require(not any(p.navigation for p in proofs) or len(proofs) == 1)
    result = _search(client, who, origin, follow=len(proofs) == 2)
    if result["status"] != "verified":
        return result
    wanted = [(p.key, eid) for p in proofs for eid in p.support]
    parts = {eid for _, eid in wanted}
    role = "navigation" if navigation else "support"
    rows = [dict(r, part_role=r["role"], role=role) for r in result["evidence"] if r["id"] in parts]
    require(rows and [(r["asset_id"], r["id"]) for r in rows] == wanted)
    return dict(status="sources", evidence=rows)


@dataclass(frozen=True)
class _Collection(edition_reader.Reader):
    counts: Counter | None = field(default=None, repr=False, compare=False)

    def _reject(self, reason: str) -> dict:
        if self.counts is not None:
            self.counts[reason] += 1
        return dict(base._EMPTY)

    def ask(self, question: str) -> dict:
        try:
            result = self._ask(self._begin(), question)
        except Exception:
            result = dict(status="withheld")
        if self.counts is not None:
            outcome = "delivered" if result["status"] == "sources" else result["status"]
            self.counts["collection_" + outcome] += 1
        return result

    def _ask(self, session, question: str) -> dict:
        who, check, record, plan = session
        request = _parse(question)
        if not request:
            return self._reject("input_rejected")
        text, pin, follow, after_pin = request
        # This exact collection shorthand is solely a definition request.
        # Resolve the untyped ID globally first and reject every other kind.
        shorthand = re.fullmatch(r"what is ([a-z]+[0-9]+[a-z]?)", text, re.I)
        lookup = "Show definition " + shorthand[1] if shorthand else text
        if not policy.permitted(lookup):
            return self._reject("input_rejected")
        eligible, hidden = _eligible(self.live, session, text, pin)
        if not eligible or not all(policy.permitted(lookup, inventory=inv) for inv in eligible.values()):
            return self._reject("scope_rejected")
        page = re.fullmatch(r"(?:show|open|find|look up) (?:physical )?page ([1-9][0-9]{0,3})", text, re.I)
        if page:
            if not pin or follow or len(eligible) != 1:
                return self._reject("page_rejected")
            mid, = eligible
            result = _page(self, who, plan, mid, int(page[1]))
            check(mid)
            return self._reject("page_rejected") if result["status"] == "abstained" else result

        # Rank only after the whole request and all eligible catalogs are pinned.
        owners = {a["id"]: (target, mid) for target, (mid, a) in plan.assets.items() if mid in eligible}
        # The request parser removes the optional question mark. Preserve it
        # for the collision veto only, without adding source pins to the key.
        command = text + ("?" if question.strip().endswith("?") else "")
        proofs = scope.witnesses(command, [a for mid, a in plan.assets.values() if mid in eligible])
        if not proofs or follow and len(proofs) != 1 or after_pin and not all(p.navigation for p in proofs):
            return self._reject("scope_rejected")
        targets = [owners[p.key][0] for p in proofs]
        if shorthand and any(plan.assets[t][1]["kind"] != "definition" for t in targets):
            return self._reject("scope_rejected")
        require(not any(t.document in hidden for t in targets))
        origin = targets[0]
        deliver = proofs
        if follow:
            if origin.key.lower() != text.lower():
                return self._reject("terminal_rejected")
            destination = _destination(plan, check, origin)
            if not destination:
                return self._reject("terminal_rejected")
            deliver = [*proofs, destination]
        elif not _standalone(plan, check, targets, navigation=proofs[0].navigation):
            return self._reject("terminal_rejected")

        for mid in eligible:
            api = base._bind(self.live, who, check, record, plan, mid)
            rt = reader.enable(handlers.Runtime(None, plan.scope, indexed=api), counts=self.counts)
            expected = {p.key: p for p in proofs if owners[p.key][1] == mid}
            if not _local(rt.indexed, who, lookup, expected):
                return self._reject("member_rejected")
            check(mid)
        if len(targets) > 1:
            result = dict(status="ambiguous", clarification=True,
                          prompt="Please specify the document, edition, version and key.",
                          options=[asdict(t) for t in targets])
        else:
            result = _deliver(self, who, origin, deliver)
            if result["status"] == "abstained":
                return self._reject("delivery_rejected")
        for mid in eligible:
            check(mid)
        if follow:
            check(plan.assets[plan.links[origin]][0])
        return result
