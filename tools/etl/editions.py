"""R04/R07/R11/R17. One local generation over separate immutable edition tickets."""
from dataclasses import dataclass
from functools import partial
from hashlib import sha256

from neat import core, rank
from neat.core import canonical, require
from neat.store import MAX_BYTES, _change
from tools.assets8a import portable
from tools.assets8a.portable import Ref
from . import embeddings, local_manifest, local_spans, source_blocks, volumes
from .hybrid import bridge, native, qualified
from .pipeline import Objects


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
    page_proof: dict | None = None
    bindings: dict[str, dict] | None = None


@dataclass(frozen=True)
class Plan:
    scope: str
    members: dict[str, Member]
    assets: dict[Target, tuple[str, dict]]
    links: dict[Target, Target]
    discovery: dict[Target, Target] | None = None


def parse(raw: bytes, approved: str) -> Plan:
    require(type(raw) is bytes and 0 < len(raw) <= local_manifest.LIMIT and sha256(raw).hexdigest() == approved)
    doc = core.decode(raw)
    spans = type(doc) is dict and doc.get("schema") == local_spans.COLLECTION
    core.shape(doc, "schema scope members links" + (" discovery" if spans else ""))
    require((spans or doc["schema"] == "editions/v1" and len(raw) <= MAX_BYTES) and canonical(doc) == raw)
    asset_limit, part_limit = (local_spans.TOTAL, local_spans.TOTAL) if spans else (2048, 4096)
    require(type(doc["members"]) is list and 1 <= len(doc["members"]) <= 16)
    require(type(doc["links"]) is list and len(doc["links"]) <= 4096)
    members, assets, links = {}, {}, {}
    originals, revisions = set(), set()
    pages = parts = 0
    for item in doc["members"]:
        require(type(item) is dict and item.get("schema") == "qualified/v3")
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
        require(pages <= 2048 and parts <= part_limit and len(assets)+len(index["assets"]) <= asset_limit)
        require(("projection" in source) == spans)
        bindings = None
        if spans:
            bindings = {a["parts"][0]["id"]: b for a, b in
                        zip(index["assets"], source["projection"]["bindings"], strict=True)}
        members[mid] = Member(data, index, occurrences, ref, source["size"], source.get("page_proof"), bindings)
        for asset in index["assets"]:
            assets[Target(*identity, asset["key"])] = (mid, asset)

    discovery = None
    if spans:
        # Navigation never supplies printed redirects or answer support.
        require(not doc["links"] and type(doc["discovery"]) is list and len(doc["discovery"]) <= 4096)
        discovery = {}
        for edge in doc["discovery"]:
            core.shape(edge, "source target")
            a, b = Target.pinned(edge["source"]), Target.pinned(edge["target"])
            require(a in assets and b in assets and a != b and a not in discovery)
            discovery[a] = b
        require(discovery.keys().isdisjoint(discovery.values()))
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
    return Plan(doc["scope"], members, assets, links, discovery)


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


def _admit(plan: Plan, local_pages: bool) -> None:
    require(type(local_pages) is bool and (local_pages or all(m.page_proof is None for m in plan.members.values())))


def _member(store: Objects, mid: str, m: Member, receipt: Ref, replay: bool) -> Ref:
    def original(ref):
        require(ref == m.ref)
        return source_blocks.load(store, ref, m.size, receipt)

    return volumes.stage(store, m.raw, mid, original, replay=replay, local_pages=m.page_proof is not None)


def stage(store: Objects, raw: bytes, approved: str, receipts: dict[str, Ref], *,
          local_pages: bool = False) -> Ref:
    plan = parse(raw, approved)
    _admit(plan, local_pages)
    require(receipts.keys() == plan.members.keys())
    slot = "EDITION-SEAL#" + approved
    locked = store.read(slot) is not None
    manifest = local_manifest.put(store, f"editions/{approved}.json", raw, not locked)
    seals = {k: _member(store, k, m, receipts[k], locked) for k, m in plan.members.items()}
    root = dict(manifest=manifest, receipts=receipts, seals=seals)
    return volumes._commit(store, slot, root, not locked)


def root(store: Objects, approved: str, seal: Ref, raw: bytes) -> dict:
    volumes._saved(store, "EDITION-SEAL#" + approved, seal)
    record = portable._json(store, seal, portable.ROOT_LIMIT)
    core.shape(record, "manifest receipts seals")
    require(record["manifest"] == local_manifest.put(store, f"editions/{approved}.json", raw, False))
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


@dataclass(frozen=True)
class _ReadOnly:
    driver: object

    def prepare(self, index, ticket, readers):
        # qualified.load reconstructs the expected projection. Native.verify reads the existing one.
        pass


def _validate(scope: str, head: dict) -> None:
    core.shape(head, "scope generation build seal access ticket")
    require(head["scope"] == scope and type(head["generation"]) is int and core.matches(core.ID, head["build"]))
    _change("EDITIONS#" + scope, head["generation"] - 1, head)
    require(head["ticket"] == core.identify("editions-ticket", {k: v for k, v in head.items() if k != "ticket"}))
    access = head["access"]
    require(type(access) is dict and access and all(core.grants(g) == g for g in access.values()))


def _sealed(store: Objects, scope: str, approved: str, seal: Ref) -> tuple[bytes, Plan]:
    volumes._saved(store, "EDITION-SEAL#" + approved, seal)
    ref = portable._json(store, seal, portable.ROOT_LIMIT)["manifest"]
    portable._ref(ref, f"editions/{approved}.json")
    require(ref["version"] == approved)
    raw = local_manifest.get(store, ref)
    plan = parse(raw, approved)
    require(plan.scope == scope)
    record = root(store, approved, seal, raw)
    require(record["seals"].keys() == record["receipts"].keys() == plan.members.keys())
    return raw, plan


def _active(store: Objects, scope: str, operator: str) -> tuple[dict, bytes, Plan]:
    require(core.matches(core.SLUG, scope))
    head = store.read("EDITIONS#" + scope)
    _validate(scope, head)
    require(all(operator in g["source"] for g in head["access"].values()))
    raw, plan = _sealed(store, scope, head["build"], head["seal"])
    require(head["access"].keys() == plan.members.keys())
    return head, raw, plan


def _load(store: Objects, graph, raw: bytes, plan: Plan, head: dict, old: dict | None,
          operator: str, *, build: bool, table_reviews: dict | None = None) -> Release:
    slot, approved, seal = "EDITIONS#" + plan.scope, head["build"], head["seal"]
    record = root(store, approved, seal, raw)
    require(head["access"].keys() == record["seals"].keys() == record["receipts"].keys() == plan.members.keys())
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
        if build:
            engine.build()
            if table_reviews and k in table_reviews:
                # Offline staging only, before this ticket is published or read-only.
                from tools.tablexy import graph as matrix_graph
                from tools.tablexy.contract import compile_review

                review = table_reviews[k]
                _, edges = compile_review(review, ticket, index)
                review.check(ticket["ticket"])
                matrix_graph.stage(engine, operator, review.digest, edges)
        else:
            engine.read_only = True
        return engine

    replay()
    preflight(plan)
    if not build:
        graph = _ReadOnly(graph.driver)
    for k, m in plan.members.items():
        engines[k] = prepare(k, m)
    replay()
    for k, engine in engines.items():
        m = plan.members[k]
        pages = {p["page"] for a in m.index["assets"] for p in a["parts"]}
        page_count = len(m.index.get("page_inventory", pages))
        require(engine.verify() == dict(assets=len(m.index["assets"]), pages=page_count,
                                        passages=len(m.occurrences), visuals=0, online=["fulltext", "vector"]))
        engine.read_only, engine.current = True, partial(live.current, k)
    require(store.read(slot) == old)
    return live


def attach(store: Objects, graph, scope: str, operator: str, *, local_pages: bool = False) -> Release:
    """Reconstruct the active ticket from persisted evidence without preparing or repairing it."""
    head, raw, plan = _active(store, scope, operator)
    _admit(plan, local_pages)
    return _load(store, graph, raw, plan, head, head, operator, build=False)


def activate(store: Objects, graph, raw: bytes, approved: str, seal: Ref, access: dict,
             *, expected: int, operator: str, local_pages: bool = False,
             table_reviews: dict | None = None) -> Release:
    """One private builder. The sole visible change is the final collection CAS."""
    plan = parse(raw, approved)
    _admit(plan, local_pages)
    slot = "EDITIONS#" + plan.scope
    old = store.read(slot)
    if old is not None:
        _validate(plan.scope, old)
    require(type(expected) is int and expected == (old["generation"] if old else 0))
    require(type(access) is dict and access.keys() == plan.members.keys())
    head = dict(scope=plan.scope, generation=expected+1, build=approved,
                seal=seal, access={k: core.grants(v) for k, v in access.items()})
    require(all(operator in g["source"] for g in head["access"].values()))
    head["ticket"] = core.identify("editions-ticket", head)
    _change(slot, expected, head)  # Enforce the exact persisted state budget before any graph work.
    replacing = old is not None and old["build"] != approved
    if replacing:
        _, prior = _sealed(store, plan.scope, old["build"], old["seal"])
        require(old["access"].keys() == prior.members.keys())
    if table_reviews is not None:
        require(type(table_reviews) is dict and table_reviews.keys() <= plan.members.keys())
        table_reviews = table_reviews.copy()
    live = _load(store, graph, raw, plan, head, old, operator, build=True, table_reviews=table_reviews)
    for mid, review in (table_reviews or {}).items():
        review.check(live.engines[mid].head["ticket"])
    if replacing:
        # Checkpoint only an observed active predecessor. A losing candidate gets no history.
        store.checkpoint(f"EDITION-PRIOR#{plan.scope}#{old['build']}", old["seal"])
    require(store.read(slot) == old and store.cas(slot, expected, head))
    return live


def rollback(store: Objects, graph, scope: str, approved: str, *, expected: int, operator: str,
             local_pages: bool = False, table_reviews: dict | None = None) -> Release:
    """Reissue an earlier approval under current grants for exactly the same originals."""
    require(core.matches(core.ID, approved) and type(expected) is int)
    old, _, current = _active(store, scope, operator)
    _admit(current, local_pages)
    require(expected == old["generation"] and approved != old["build"])
    prior = store.read(f"EDITION-PRIOR#{scope}#{approved}")
    core.shape(prior, "generation ref")
    require(type(prior["generation"]) is int and prior["generation"] == 1)
    raw, target = _sealed(store, scope, approved, prior["ref"])
    grants = {canonical(m.ref): old["access"][k] for k, m in current.members.items()}
    require(grants.keys() == {canonical(m.ref) for m in target.members.values()})
    access = {k: grants[canonical(m.ref)] for k, m in target.members.items()}
    require(store.read("EDITIONS#" + scope) == old)
    return activate(store, graph, raw, approved, prior["ref"], access, expected=expected, operator=operator,
                    local_pages=local_pages, table_reviews=table_reviews)
