"""R04/R07/R08/R11/R15. Review has no writes. Activation uses the existing ticket CAS."""
from base64 import b64decode
from dataclasses import replace

from neat import core, handlers, query
from neat.core import require
from neat.graph import NeoGraph
from neat.local_client import ask, open_source
from tools.assets8a import portable
from . import view
from .graph import Checked, LocalGraph
from .pipeline import Objects, SCOPE, _build, _open, sealed


def runtime(store: Objects, graph=None) -> handlers.Runtime:
    return handlers.Runtime(store, SCOPE, graph or LocalGraph(store), "local", "local", selector="evidence_first")


def registry(rt: handlers.Runtime, run: str, who: str, *, edition: str, generation: int) -> view.Registry:
    """Open the complete local registry for a currently authorized whole-source reader."""
    require(rt.scope == SCOPE and core.matches(core.SLUG, run))
    head = query.current(rt, who, source=True)
    require(type(generation) is int and 0 < generation < 2**63 and generation == head["generation"]
            and edition == head["edition"] and query.current(rt, who) == head)
    record = dict(generation=1, ref=sealed(rt.store, run))
    require(rt.store.read("REGISTRY#" + head["build"]) == record)
    _, root = _build(rt.store, run, None)
    require(root["build"] == head["build"])
    index, _ = query.snapshot(rt, head)
    for asset in index["assets"]:
        query.authorized_path(rt, head, who, index, asset["key"])
    result = view.project(head, index, core.decode(rt.store.get(root["entries"])))
    require(rt.store.read("REGISTRY#" + head["build"]) == record and sealed(rt.store, run) == record["ref"])
    require(query.current(rt, who, source=True) == head)
    return result


def _reopen(rt: handlers.Runtime, build: str) -> int:
    head = query.current(rt, "reader", source=True)
    require(head["build"] == build)
    index, sources = query.snapshot(rt, head)
    seen = set()
    for asset in index["assets"]:
        path, chain = query.authorized_path(rt, head, "reader", index, asset["key"])
        response = ask(rt, asset["key"], edition=head["edition"], generation=head["generation"])
        require(response["status"] == "verified" and response["path"] == path)
        expected = [(a, p) for a in chain for p in a["parts"]]
        for row, (a, p) in zip(response["evidence"], expected, strict=True):
            link = query._link(head, p)
            require(row == dict(p, asset=a["key"], kind=a["kind"], link=link))
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            raw = sources[p["document"]]
            for span, code, data in ((None, 200, raw), ("bytes=0-15", 206, raw[:16])):
                result = open_source(rt, link, span)
                require(result["statusCode"] == code and b64decode(result["body"], validate=True) == data)
    require(query.current(rt, "reader", source=True) == head)
    return len(seen)


def review(rt: handlers.Runtime, run: str, active: bool = False) -> dict:
    head = query.current(rt, "reader", source=True) if active else None
    if active:
        require(rt.scope == SCOPE and core.matches(core.SLUG, run))
        require(rt.store.read("REGISTRY#" + head["build"]) == dict(generation=1, ref=sealed(rt.store, run)))
    seal, root = _build(rt.store, run, None, replay=True)
    info = _open(rt.store, root["plan"])
    checked = _reopen(rt, root["build"]) if active else 0
    require(not active or (checked == root["counts"]["evidence"]
                           and query.current(rt, "reader", source=True) == head))
    return dict(root["counts"], sha256=seal["sha256"], build=root["build"], reopened=checked,
                scope=info["scope"], edition=info["edition"], run=run, expected=info["expected"],
                generation=head["generation"] if active else None,
                plan=root["plan"]["sha256"], e5=info["e5"] is not None)


def _validate_head(head: dict) -> None:
    core.shape(head, "scope build edition generation access ticket")
    require(type(head["generation"]) is int and head["generation"] > 0)
    require(head["scope"] == SCOPE and core.grants(head["access"]) == head["access"])
    require(head["ticket"] == core.identify("ticket", {k: v for k, v in head.items() if k != "ticket"}))


def _active(store: Objects, head: dict) -> tuple[portable.Ref, dict]:
    """Reopen the approved release for a grant update or rollback checkpoint."""
    _validate_head(head)
    record = store.read("REGISTRY#" + head["build"])
    core.shape(record, "generation ref")
    require(type(record["generation"]) is int and record["generation"] == 1)
    root = portable._json(store, record["ref"], portable.ROOT_LIMIT)
    info = _open(store, root["plan"])
    require(root["build"] == head["build"] and info["edition"] == head["edition"]
            and info["scope"] == head["scope"] and info["expected"] < head["generation"])
    previous, verified = _build(store, info["run"], None)
    require(previous == record["ref"])
    return previous, verified


def prepare(store: Objects, backend, index: dict, old: dict | None, head: dict) -> None:
    """One readiness gate for approved builds and direct same-build grant changes."""
    if isinstance(backend, Checked):
        candidate = backend
        require(candidate.old == old)
    else:
        require(old and head["build"] == old["build"])
        _, root = _active(store, old)
        candidate = Checked(backend, old, root)
    require(head["scope"] == SCOPE and candidate.root["build"] == head["build"])
    info = _open(store, candidate.root["plan"])
    native = info["e5"] is not None and isinstance(candidate.graph, NeoGraph)
    require(candidate.encoder is None or native)
    require(store.read("HEAD#" + SCOPE) == old)
    candidate.prepare(index, head["ticket"], head["access"]["read"])
    if native:
        from .hybrid import bench

        rt = runtime(store, candidate.graph)
        bench.prepare(rt, info["run"], candidate.root, head, old, candidate.encoder)
    require(store.read("HEAD#" + SCOPE) == old)


def publish(rt: handlers.Runtime, run: str, approved: str, expected: int, rollback: bool = False,
            *, encoder=None) -> dict:
    require(type(expected) is int and 0 <= expected < 2**63 - 1)
    require(type(rollback) is bool and core.matches(core.SLUG, run))
    require(rt.scope == SCOPE)
    seal = sealed(rt.store, run)
    require(approved == seal["sha256"])
    old = rt.store.read("HEAD#" + SCOPE)
    require(expected == (old["generation"] if old else 0))
    if old:
        _validate_head(old)
    # Check the publication request against metadata before opening originals.
    root = portable._json(rt.store, seal, portable.ROOT_LIMIT)
    info = _open(rt.store, root["plan"])
    require(info["run"] == run)
    if rollback:
        require(old and old["build"] != root["build"] and info["expected"] < expected)
        require(rt.store.read("PRIOR#" + root["build"]) == dict(generation=1, ref=seal))
    else:
        require(expected == info["expected"])
    verified, root = _build(rt.store, run, None, replay=True)
    require(verified == seal)
    event = dict(build=root["build"], expected=expected)
    if old:
        previous, _ = _active(rt.store, old)
        require(rt.store.read("HEAD#" + SCOPE) == old)
        rt.store.checkpoint("PRIOR#" + old["build"], previous)
    else:
        event["access"] = dict(read=["reader", "limited"], source=["reader"])

    candidate = Checked(rt.graph, old, root, encoder)
    return handlers.index(event, None, runtime=replace(rt, graph=candidate))
