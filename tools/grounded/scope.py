"""R13/R46/R71. Required witnesses over already authorized collection members."""
from neat import intent, nlp
from neat.core import require
from tools.indexed.selection import Pick
from . import policy, printed


def _direct(assets: list[dict], kind: str, name: str) -> list[Pick]:
    matches = []
    for asset in assets:
        if kind and asset["kind"] != kind:
            continue
        label = printed.identity(asset)
        if not label or label[1] != name:
            # Never reinterpret a conflicting literal key as the other owner's label.
            if asset["key"].lower() == name:
                return []
            continue
        parts = tuple(p["id"] for p in printed.nonrows(asset))
        matches.append(Pick(asset["id"], parts))
    return matches


def _expected(question: str, assets: list[dict], owners: set[str]) -> list[Pick]:
    text = policy._unframe(question)
    passages = printed.text_owners(text, assets, original=question)
    if passages is not None:
        return [Pick(a["id"], tuple(p["id"] for p in a["parts"]), navigation=True) for a in passages]
    subject = intent.NAV_VERB.sub("", text)
    kind, name = printed._requested(subject)
    if name:
        return _direct(assets, kind, name)

    # Only the three pure witness checks use the full asset ID as the owner
    # field. Never rewrite a member inventory, rank, routing key or path.
    views = [dict(a, key=a["id"]) for a in assets]
    proof = (policy._definitions(subject, views, owners) or policy._caption(text, views, owners)
             or policy._passage(text, views, owners))
    return proof[1]


def witnesses(question: str, assets: list[dict]) -> list[Pick]:
    """Necessary proofs, never nominations. Require every one on a validated local route."""
    labels = {a["id"]: printed.identity(a) for a in assets}
    require(len(labels) == len(assets))
    picks = _expected(question, assets, set(labels))
    found = {p.key for p in picks}
    if not 1 <= len(found) == len(picks) <= nlp.LIMIT:
        return []
    if len({labels[aid][0] if labels[aid] else None for aid in found}) > 1:
        return []
    selected = {labels[aid] for aid in found}
    for a in assets:
        label = labels[a["id"]]
        if not label or label not in selected:
            continue
        # A title or a purpose must not silently choose a particular edition.
        if a["id"] not in found or (label[0] != "definition" and not printed._consistent(a, label)):
            return []
    return picks


def destination(plan, check, origin) -> Pick | None:
    """An authorized single hop must end on an independent printed witness."""
    target = plan.links.get(origin)
    if not target or target in plan.links:
        return None
    mid, asset = plan.assets[target]
    check(mid)
    if not printed.terminal(asset):
        return None
    # The See line pins this original separately. Its internal key must also
    # identify exactly one printed heading or opening on that original.
    proof = witnesses(target.key, plan.members[mid].index["assets"])
    if len(proof) == 1 and proof[0].key == asset["id"]:
        return proof[0]
    return None
