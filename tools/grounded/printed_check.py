"""Two fair publications. Independent physical identity pins, same Search/Source checks."""
import argparse
from base64 import b64decode
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from unittest.mock import patch

from neat import core, handlers
from neat.core import require
from neat.local_client import ask, open_source
from tools.etl.hybrid import native, qualified
from tools.indexed import rendition
from tools.indexed.__main__ import launcher
from tools.indexed.normalized import Adapter
from tools.indexed.reader import Reader
from .reader import enable
from .printed_book import ASSETS, QUESTIONS


def _extract():
    from neat.fixtures import _draw
    from tools.assets8a.inventory import inventory

    documents, originals = {}, {}
    for name in ("guide", "manual"):
        items = [(k, t, q) for d, k, t, q in ASSETS if d == name]
        pdf = _draw([(f"S-{i}", [q]) for i, (_, _, q) in enumerate(items, 1)])
        originals[name] = pdf
        audit = inventory(pdf, "test", "r1", name, "v1", list(range(1, len(items)+1)))
        source = dict(key=f"sources/test/r1/{name}.pdf", version="v1", sha256=sha256(pdf).hexdigest())
        require(audit["page_count"] == len(items) and audit["sha256"] == source["sha256"])
        occurrences = {o["caption"]: o["id"] for o in audit["assets"]}
        assets = []
        for (key, kind, quote), page in zip(items, audit["pages"], strict=True):
            number = len(assets)+1
            require((page["page"], page["label"], page["method"]) == (number, f"S-{number}", "native"))
            require([r["text"] for r in page["lines"]] == [f"Page S-{number}", quote])
            require((quote in occurrences) == (kind in ("figure", "table")))
            part = dict(page=number, label=page["label"], method="native", line=2, quote=quote,
                        role="caption" if quote in occurrences else "passage",
                        occurrence=occurrences.get(quote), region=None)
            assets.append(dict(key=key, kind=kind, parts=[part]))
        documents[name] = dict(source=source, pages=len(items), assets=assets)
    return core.canonical(dict(schema="qualified/v2", scope="test", edition="r1",
                               documents=documents, links=[])), originals


BUILD = "afd3d8333c2566bd6d5fadf6705847c7329b9fbf9c50faf5406c5f4d03c41cdb"
PDF = {"guide": "43f38f67630d8387708cf8da1582c1b0b2c7c7d4a2932ae8bc22900ae310a44a",
       "manual": "2e8407bd77a85b26dda39f83ee2c27a281fdf28ff4eb77770410d5534c86ffa9"}
OCCURRENCES = {
    "T8": "b5062a01ce3d1f2c9c402118b7e115ad11135787e30b3c78dd1856497c487977",
    "F6": "a4a99b9d16b4f98d52d4bda538235d992fb94c59d16fb7673c0e42be9c05aafd",
    "F5": "59f6e6b82cb2e80865151e2a6c15e32695059579fb0ce82d9dd7f737baaf988b",
    "price": "2398d869543e848741a516c57de00a1c8c94aabd94d7c206f3882f101ae00cdd",
    "drawing": "7d339bcbfc811c9175a458fc05861c580acc2822625dae7cb3b674811fa8af02",
    "F2": "28c895cdeccbaf307d5260cf571de22834922b9d750971254eb85bc985021adf",
    "T4": "d2e44f1591eda3b9fb739d3d5d1974103495f2f270e5941a6a9dbff0b02336c1",
}


def build(graph):
    with rendition.workers(1) as pool:
        raw, originals = pool.submit(_extract).result()
    digest = sha256(raw).hexdigest()
    require(core.identify("qualified/v2", digest) == BUILD)
    require({k: sha256(v).hexdigest() for k, v in originals.items()} == PDF)
    head = dict(scope="test", edition="r1", generation=1, build=BUILD,
                access=dict(read=["reader", "limited"], source=["reader"]))
    head["ticket"] = core.identify("ticket", head)

    def current(who):
        require(who in head["access"]["read"])
        return deepcopy(head)

    def original(who, ref):
        native.check(head, current(who), who)
        name, = [d for d, item in core.decode(raw)["documents"].items() if item["source"] == ref]
        return dict(ref), originals[name]

    def verify(doc):
        return core.canonical(doc) == raw

    engine, index = qualified.load(graph, current, "reader", digest, lambda: raw, verify)
    counts = engine.build()
    require((counts["pages"], counts["assets"], counts["passages"]) == (12, 12, 12))
    adapter = Adapter(engine, digest, lambda: raw, verify, original)
    require(adapter.snapshot("reader") == index)
    return handlers.Runtime(None, "test", graph, "local", "local", indexed=Reader(adapter, "v1")), originals


def expected(status, keys):
    def asset(key):
        doc, _, kind, _ = next(a for a in ASSETS if a[1] == key)
        return dict(id=core.identify("asset", BUILD, doc, key, kind), kind=kind)

    if status == "ambiguous":
        return dict(status=status, clarification=True, options=[asset(k) for k in keys],
                    prompt="Please specify the full identifier or qualified name.")
    if status not in ("sources", "verified"):
        return dict(status="abstained")
    key, = keys
    doc, _, kind, quote = next(a for a in ASSETS if a[1] == key)
    number = [k for d, k, _, _ in ASSETS if d == doc].index(key)+1
    aid = asset(key)["id"]
    occurrence = OCCURRENCES.get(key)
    role = "caption" if occurrence else "passage"
    anchor = dict(page=number, label=f"S-{number}", line=2, quote=quote, method="native", occurrence=occurrence)
    eid = core.identify("qualified-segment", aid, dict(anchor, role=role, region=None))
    link = f"/pilot/v1/source/{eid}?edition=r1&generation=1&build={BUILD}&document={doc}&page={number}#page={number}"
    row = dict(anchor, link=link, asset=key, asset_id=aid, kind=kind, id=eid, document=doc, index=number-1,
               quote_sha256=sha256(quote.encode()).hexdigest(), part_role=role, role="support")
    hit = dict(seed=key, basis="hybrid", relevance="lookup", path=[dict(id=aid, via="DIRECT", evidence=[eid])])
    route = dict(path=hit["path"]) if status == "verified" else dict(hits=[hit])
    return dict(route, status=status, candidates=[key], evidence=[row], scope="test", edition="r1",
                generation=1, build=BUILD, view="original_page_only", sources={doc: dict(version="v1", sha256=PDF[doc])})


def measure(rt, originals):
    counts, misses = Counter(), []
    engine = rt.indexed.adapter.engine
    with patch.object(engine, "nominate", wraps=engine.nominate) as calls:
        for pins in (dict(who="limited"), dict(edition="r2"), dict(generation=2)):
            require(ask(rt, QUESTIONS[0][0], **pins) == dict(status="withheld"))
        require(not calls.called)
        for i, (question, status, keys) in enumerate(QUESTIONS, 1):
            before = calls.call_count
            got = ask(rt, question, edition="r1", generation=1)
            gold = expected(status, keys)
            require(got["status"] in ("abstained", "ambiguous", "sources", "verified"))
            matched = core.canonical(got) == core.canonical(gold)
            if status == "blocked":
                matched &= before == calls.call_count
            if not matched:
                misses.append(i)
            counts[status] += matched
            rows = got.get("evidence", [])
            counts["wrong_support"] += bool(rows) and not matched
            extra = Counter(r["link"] for r in rows) - Counter(r["link"] for r in gold.get("evidence", []))
            counts["extra"] += extra.total()
            for row in rows:
                link, pdf = row["link"], originals[row["document"]]
                full, span = open_source(rt, link), open_source(rt, link, "bytes=5-23")
                require(full["statusCode"] == 200 and b64decode(full["body"], validate=True) == pdf)
                require(span["statusCode"] == 206 and b64decode(span["body"], validate=True) == pdf[5:24])
                require(span["headers"]["Content-Range"] == f"bytes 5-23/{len(pdf)}")
                require(open_source(rt, link, who="limited")["statusCode"] == 404)
                require(open_source(rt, link.replace("edition=r1", "edition=r2"))["statusCode"] == 404)
                counts["pairs"] += 1
        counts["nominations"] = calls.call_count
    return dict(counts, misses=misses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", action="store_true")
    with launcher(parser.parse_args().standalone) as graph:
        rt, originals = build(graph)
        stages = Counter()
        result = measure(enable(rt, counts=stages), originals)
        result["stages"] = dict(stages)
        require(stages["nominations"] == result["nominations"])
    print(core.canonical(result).decode())
    return int(bool(result["misses"]))


if __name__ == "__main__":
    raise SystemExit(main())
