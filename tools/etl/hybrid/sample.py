"""Exercise an offline handoff from the PDF worker to a distinct E5 process."""
from hashlib import sha256
import os
import sys

from neat import core
from neat.core import require
from tools.etl import pipeline as etl
from . import qualified
from .test_import import fixture


def _extract():
    from neat.fixtures import _draw
    from tools.assets8a.inventory import inventory

    doc = fixture()
    quotes = [a["parts"][0]["quote"] for a in doc["assets"]]
    raw = _draw([("P-1", quotes)])
    source = doc["source"]
    source["sha256"] = sha256(raw).hexdigest()
    data = inventory(raw, doc["scope"], doc["edition"], doc["document"], source["version"])
    page, = data["pages"]
    require(data["sha256"] == source["sha256"] and page["label"] == "P-1")
    require([r["text"] for r in page["lines"]] == ["Page P-1"] + quotes)
    ids = {a["caption"]: a["id"] for a in data["assets"]}
    require(len(ids) == 2)
    for asset in doc["assets"]:
        p, = asset["parts"]
        p.update(line=p["line"]+1, occurrence=ids.get(p["quote"]))
    return os.getpid(), core.canonical(doc)


def exercise(graph):
    with etl.processes(1) as parser:
        pid, raw = parser.submit(_extract).result()
    require(pid != os.getpid() and "docling_parse" not in sys.modules)
    digest = sha256(raw).hexdigest()
    head = dict(scope="test", edition="r1", generation=1, build=core.identify("qualified/v1", digest),
                access=dict(read=["reader"], source=["reader"]))
    head["ticket"] = core.identify("ticket", head)
    engine, index = qualified.load(graph, lambda _: head.copy(), "reader", digest, lambda: raw,
                                   lambda m: core.canonical(m) == raw)
    result = engine.build()
    require(engine.build() == result and len(engine.pages) == 1 and len(engine.edges) == 3)
    require(len({r["occurrence"] for r in engine.rows.values() if "occurrence" in r}) == 2)
    for key, expected in (("switch", ("ambiguous", ["A1", "A2"])),
                          ("detent", ("redirect", ["detent", "A1"])),
                          ("A2", ("direct", ["A2"])), ("A9", ("abstained", []))):
        require(qualified.resolve(engine, index, "reader", key, edition="r1", generation=1) == expected)
    return dict(result, edges=len(engine.edges), occurrences=2, redirects=1, branches=1,
                routes=4, independent_parser=True)
