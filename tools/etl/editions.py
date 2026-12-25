"""R04/R07/R11/R17. One local generation over separate immutable edition tickets."""
from dataclasses import dataclass
from functools import partial
from hashlib import sha256

from neat import core, rank
from neat.core import canonical, require
from neat.store import MAX_BYTES
from tools.assets8a import portable
from tools.assets8a.portable import Ref
from . import embeddings, source_blocks, volumes
from .hybrid import bridge, native, qualified
from .pipeline import Objects, _object


@dataclass(frozen=True)
class Target:
    document: str
    edition: str
    version: str
    key: str

    @classmethod
    def pinned(cls, row: dict):
        core.shape(row, "document edition version key")
        require(all(type(x) is str and 0 < len(x) <= 240 for x in row.values()))
        return cls(**row)


@dataclass(frozen=True)
class Member:
    raw: bytes
    index: dict
    occurrences: dict[str, str | None]
    ref: Ref
    size: int


@dataclass(frozen=True)
class Plan:
    scope: str
    members: dict[str, Member]
    assets: dict[Target, tuple[str, dict]]
    links: dict[Target, Target]


def parse(raw: bytes, approved: str) -> Plan:
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES and sha256(raw).hexdigest() == approved)
    doc = core.decode(raw)
    core.shape(doc, "schema scope members links")
    require(doc["schema"] == "editions/v1" and canonical(doc) == raw)
    require(type(doc["members"]) is list and 1 <= len(doc["members"]) <= 16)
    require(type(doc["links"]) is list and len(doc["links"]) <= 4096)
    members, assets, links = {}, {}, {}
    originals, revisions = set(), set()
    pages = parts = 0
    for item in doc["members"]:
        data = canonical(item)
        mid = sha256(data).hexdigest()
        index, occurrences, _ = bridge.project(data, mid, lambda value: value == item, volume=True)
        require(index["scope"] == doc["scope"] and len(item["documents"]) == 1 and not item["links"])
        (name, source), = item["documents"].items()
        ref = source["source"]
        portable._ref(ref, ref["key"])
        identity = (name, item["edition"], ref["version"])
        require(identity not in revisions and ref["sha256"] not in originals)
        revisions.add(identity)
        originals.add(ref["sha256"])
        pages += source["pages"]
        parts += len(occurrences)
        require(pages <= 2048 and parts <= 4096 and len(assets)+len(index["assets"]) <= 2048)
        members[mid] = Member(data, index, occurrences, ref, source["size"])
        for asset in index["assets"]:
            assets[Target(*identity, asset["key"])] = (mid, asset)

    for link in doc["links"]:
        core.shape(link, "source target")
        a, b = Target.pinned(link["source"]), Target.pinned(link["target"])
        require(a in assets and b in assets and a not in links and assets[a][0] != assets[b][0])
        require(all(core.matches(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", x.key) for x in (a, b)))
        asset = assets[a][1]
        require(asset["kind"] in ("definition", "text") and len(asset["parts"]) == 1)
        witness = f"{a.key}: See {b.key} in {b.document} {b.edition} {b.version}."
        require(asset["parts"][0]["quote"] == witness)
        links[a] = b
    require(links.keys().isdisjoint(links.values()))
    return Plan(doc["scope"], members, assets, links)


def preflight(plan: Plan) -> int:
    """Use the encoder's pinned no-truncation tokenizer, including its special tokens."""
    tokenizer, _ = embeddings._load(rank.model_dir())
    profile = embeddings.profile()
    peak = 0
    for _, asset in plan.assets.values():
        for part in asset["parts"]:
            length = len(tokenizer.encode(profile["prefix"] + part["quote"]).ids)
            if not 0 < length <= profile["max_tokens"]:
                raise ValueError("passage_token_limit")
            peak = max(peak, length)
    return peak


def _member(store: Objects, mid: str, m: Member, receipt: Ref, replay: bool) -> Ref:
    def original(ref):
        require(ref == m.ref)
        return source_blocks.load(store, ref, m.size, receipt)

    return volumes.stage(store, m.raw, mid, original, replay=replay)


def stage(store: Objects, raw: bytes, approved: str, receipts: dict[str, Ref]) -> Ref:
    plan = parse(raw, approved)
    require(receipts.keys() == plan.members.keys())
    slot = "EDITION-SEAL#" + approved
    locked = store.read(slot) is not None
    manifest = _object(store, f"editions/{approved}.json", raw, not locked)
    seals = {k: _member(store, k, m, receipts[k], locked) for k, m in plan.members.items()}
    root = dict(manifest=manifest, receipts=receipts, seals=seals)
    return volumes._commit(store, slot, root, not locked)


def root(store: Objects, approved: str, seal: Ref, raw: bytes) -> dict:
    volumes._saved(store, "EDITION-SEAL#" + approved, seal)
    record = portable._json(store, seal, portable.ROOT_LIMIT)
    core.shape(record, "manifest receipts seals")
    require(record["manifest"] == _object(store, f"editions/{approved}.json", raw, False))
    return record


@dataclass(frozen=True)
class Release:
    store: Objects
    raw: bytes
    head: dict
    engines: dict[str, native.Native]

    def current(self, mid: str, who: str) -> dict:
        head = self.head
        require(self.store.read("EDITIONS#" + head["scope"]) == head)
        ticket = self.engines[mid].head
        require(ticket["collection"] == head["ticket"] and ticket["access"] == head["access"][mid]
                and ticket["build"] == core.identify("qualified/v3", mid))
        native.check(ticket, ticket, who)
        return ticket


def _ticket(head: dict, mid: str, m: Member, seal: Ref) -> dict:
    ticket = dict(scope=head["scope"], edition=m.index["edition"], generation=head["generation"],
                  build=m.index["build"], seal=seal, collection=head["ticket"], access=head["access"][mid])
    return dict(ticket, ticket=core.identify("ticket", ticket))


def activate(store: Objects, graph, raw: bytes, approved: str, seal: Ref, access: dict,
             *, expected: int, operator: str) -> Release:
    """One private builder. The sole visible change is the final collection CAS."""
    plan = parse(raw, approved)
    slot = "EDITIONS#" + plan.scope
    old = store.read(slot)
    require(type(expected) is int and expected == (old["generation"] if old else 0))
    record = root(store, approved, seal, raw)
    require(access.keys() == record["seals"].keys() == record["receipts"].keys() == plan.members.keys())
    head = dict(scope=plan.scope, generation=expected+1, build=approved,
                seal=seal, access={k: core.grants(v) for k, v in access.items()})
    require(all(operator in g["source"] for g in head["access"].values()))
    head["ticket"] = core.identify("editions-ticket", head)
    engines = {}
    live = Release(store, raw, head, engines)

    def replay():
        require(store.read(slot) == old and root(store, approved, seal, raw) == record)
        for k, m in plan.members.items():
            require(_member(store, k, m, record["receipts"][k], True) == record["seals"][k])

    def prepare(k, m):
        pin = record["seals"][k]
        ticket = _ticket(head, k, m, pin)

        def staging(who):
            require(who == operator and store.read(slot) == old)
            return ticket

        read = partial(volumes.check, store, k, pin)
        engine, index = qualified.load(graph, staging, operator, k, read, lambda d: canonical(d) == m.raw, volume=True)
        require(index == m.index and engine.head == ticket)
        engine.build()
        return engine

    replay()
    preflight(plan)
    for k, m in plan.members.items():
        engines[k] = prepare(k, m)
    replay()
    for k, engine in engines.items():
        m = plan.members[k]
        pages = {p["page"] for a in m.index["assets"] for p in a["parts"]}
        require(engine.verify() == dict(assets=len(m.index["assets"]), pages=len(pages),
                                        passages=len(m.occurrences), visuals=0, online=["fulltext", "vector"]))
        engine.read_only, engine.current = True, partial(live.current, k)
    require(store.read(slot) == old and store.cas(slot, expected, head))
    return live
