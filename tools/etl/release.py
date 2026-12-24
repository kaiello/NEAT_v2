"""R04/R07/R08/R11/R15. Review has no writes. Activation uses the existing ticket CAS."""
from base64 import b64decode
from dataclasses import replace

from neat import core, handlers, query
from neat.core import require
from neat.local_client import ask, open_source
from .graph import Checked, LocalGraph
from .pipeline import Objects, SCOPE, _build, _open, sealed


def runtime(store: Objects, graph=None) -> handlers.Runtime:
    return handlers.Runtime(store, SCOPE, graph or LocalGraph(store), "local", "local", selector="evidence_first")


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
    seal, root = _build(rt.store, run, None, replay=True)
    info = _open(rt.store, root["plan"])
    checked = _reopen(rt, root["build"]) if active else 0
    require(not active or (checked == root["counts"]["evidence"]
                           and query.current(rt, "reader", source=True) == head))
    return dict(root["counts"], sha256=seal["sha256"], build=root["build"], reopened=checked,
                scope=info["scope"], edition=info["edition"], run=run, expected=info["expected"],
                plan=root["plan"]["sha256"], e5=info["e5"] is not None)


def publish(rt: handlers.Runtime, run: str, approved: str, expected: int, rollback: bool = False) -> dict:
    require(type(expected) is int and type(rollback) is bool and core.matches(core.SLUG, run))
    require(rt.scope == SCOPE and approved == sealed(rt.store, run)["sha256"])
    old = rt.store.read("HEAD#" + SCOPE)
    require(expected == (old["generation"] if old else 0))
    if old:
        core.shape(old, "scope build edition generation access ticket")
        require(old["scope"] == SCOPE and core.grants(old["access"]) == old["access"])
        require(old["ticket"] == core.identify("ticket", {k: v for k, v in old.items() if k != "ticket"}))
    seal, root = _build(rt.store, run, None, replay=True)
    require(approved == seal["sha256"])
    info = _open(rt.store, root["plan"])
    if rollback:
        require(old and old["build"] != root["build"] and rt.store.read("PRIOR#" + root["build"])
                == dict(generation=1, ref=seal))
    else:
        require(expected == info["expected"])
    event = dict(build=root["build"], expected=expected)
    if old:
        previous = rt.store.read("REGISTRY#" + old["build"])
        require(previous)
        rt.store.checkpoint("PRIOR#" + old["build"], previous["ref"])
    else:
        event["access"] = dict(read=["reader", "limited"], source=["reader"])
    return handlers.index(event, None, runtime=replace(rt, graph=Checked(rt.graph)))
