"""R07/R15/R52. Reuse the sealed ETL vectors and the reader's evidence and source gates."""
from hashlib import sha256

from neat import core, evidence, query
from neat.core import require
from tools.etl import embeddings, pipeline as etl, view
from tools.assets8a import portable
from .native import Native, check


def stage(rt, run: str, encoder=None, *, operator: str = "reader") -> Native:
    def current(who):
        head = query.current(rt, who)
        require(rt.scope == etl.SCOPE and query.current(rt, who, source=True) == head)
        require(rt.store.read("REGISTRY#" + head["build"]) == dict(generation=1, ref=etl.sealed(rt.store, run)))
        return head

    head = current(operator)
    _, root = etl._build(rt.store, run, None)
    require(root["build"] == head["build"] and etl._open(rt.store, root["plan"])["e5"] == embeddings.profile())
    engine = _engine(rt, root, head, current, encoder, operator)
    engine.read_only = True
    return engine


def prepare(rt, run: str, root: dict, head: dict, old: dict | None, encoder=None) -> None:
    """Only a private builder sees the candidate. Never return its temporary grant."""
    operator = next(iter(head["access"]["source"]), None)

    def staging(who):
        require(who == operator and rt.store.read("HEAD#" + etl.SCOPE) == old)
        require(rt.store.read("REGISTRY#" + head["build"]) == dict(generation=1, ref=etl.sealed(rt.store, run)))
        return head

    staging(operator)
    _engine(rt, root, head, staging, encoder, operator).build()
    staging(operator)


def _engine(rt, root: dict, head: dict, current, encoder, operator: str | None) -> Native:
    index, originals = query.snapshot(rt, head)
    registry = view.project(head, index, core.decode(rt.store.get(root["entries"])))
    by_line = {}
    for ref in root["shards"]:
        shard = portable._json(rt.store, ref, portable.PAGE_LIMIT)
        task = shard["task"]
        if task["stage"] == "e5":
            for row in shard["result"]["rows"]:
                by_line[task["document"], task["page"], row["line"]] = row
    vectors = {}
    for asset in index["assets"]:
        for p in asset["parts"]:
            row = by_line[p["document"], p["page"], p["line"]]
            require(row["sha256"] == sha256(p["quote"].encode()).hexdigest())
            vectors[p["id"]] = row["vector"]
    occurrences = {eid: entry["occurrence"] for eid, entry in registry.entries.items()}
    engine = Native(rt.graph, current, head, index, vectors, occurrences, encoder=encoder,
                    originals=originals, operator=operator, edges=registry.edges)
    for row in engine.rows.values():
        entry = registry.entries[row["evidence"]]
        row.update({key: entry[key] for key in ("role", "header", "origin") if entry[key] is not None})
    return engine


def retrieve(rt, native: Native, who: str, question: str, *, edition: str, generation: int) -> dict:
    """Restrict delivery to the indexed shortlist AND the incumbent's complete proof."""
    pins = dict(edition=edition, generation=generation)
    found = native.compare(who, question, **pins)
    head = native.head
    check(head, query.current(rt, who, source=True), who)
    result = query.lookup(rt, who, dict(pins, question=question))
    check(head, native.current(who), who)
    if not set(result.get("candidates", [])) <= set(found.ranks["hybrid"][:evidence.LIMIT]):
        return dict(status="abstained")
    for part in result.get("evidence", []):
        row = native.rows[head["ticket"] + ":" + part["id"]]
        require(row["key"] == part["asset"] and row["quote"] == part["quote"]
                and row["document"] == part["document"] and row["page"] == part["page"]
                and part["link"] == query._link(head, part))
        part.update(asset_id=row["asset"], occurrence=row.get("occurrence"))
        if "cells" in row:
            part["cells"] = row["cells"]
    return result
