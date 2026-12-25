"""Real single-member Search and Source with two synthetic publications."""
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
from .theatre import ASSETS, QUESTIONS


def _extract():
    from neat.fixtures import _draw
    from tools.assets8a.inventory import inventory

    documents, originals = {}, {}
    for name in ("guide", "manual"):
        items = [(k, t, q) for d, k, t, q in ASSETS if d == name]
        pdf = _draw([(f"B-{i}", [q]) for i, (_, _, q) in enumerate(items, 1)])
        originals[name] = pdf
        audit = inventory(pdf, "test", "r1", name, "v1", list(range(1, len(items)+1)))
        source = dict(key=f"sources/test/r1/{name}.pdf", version="v1", sha256=sha256(pdf).hexdigest())
        require(audit["page_count"] == len(items) and audit["sha256"] == source["sha256"])
        occurrences = {o["caption"]: o["id"] for o in audit["assets"]}
        assets = []
        for (key, kind, quote), page in zip(items, audit["pages"], strict=True):
            number = len(assets)+1
            require((page["page"], page["label"], page["method"]) == (number, f"B-{number}", "native"))
            require([r["text"] for r in page["lines"]] == [f"Page B-{number}", quote])
            require((quote in occurrences) == (kind in ("figure", "table")))
            part = dict(page=number, label=page["label"], method="native", line=2, quote=quote,
                        role="caption" if quote in occurrences else "passage",
                        occurrence=occurrences.get(quote), region=None)
            assets.append(dict(key=key, kind=kind, parts=[part]))
        documents[name] = dict(source=source, pages=len(items), assets=assets)
    return core.canonical(dict(schema="qualified/v2", scope="test", edition="r1",
                               documents=documents, links=[])), originals


BUILD = "021e97f11853c37ced2c83d5d325fecef9d3310aa32e1fcee94c2b894dbf1baa"
PDF = {"guide": "75a345f09c3a6aa950644760600775bd0d5f225f65587f6c2a0d29e3f22db80f",
       "manual": "d4a638b746b3e100c1271d3c153beeb6cd4876f98feb24b5d15ff3087f8bdc7c"}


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
    if status != "sources":
        return dict(status="abstained")
    key, = keys
    doc, _, kind, quote = next(a for a in ASSETS if a[1] == key)
    number = [k for d, k, _, _ in ASSETS if d == doc].index(key)+1
    aid = asset(key)["id"]
    anchor = dict(page=number, label=f"B-{number}", line=2, quote=quote, method="native", occurrence=None)
    eid = core.identify("qualified-segment", aid, dict(anchor, role="passage", region=None))
    link = f"/pilot/v1/source/{eid}?edition=r1&generation=1&build={BUILD}&document={doc}&page={number}#page={number}"
    row = dict(anchor, link=link, asset=key, asset_id=aid, kind=kind, id=eid, document=doc, index=number-1,
               quote_sha256=sha256(quote.encode()).hexdigest(), part_role="passage", role="support")
    hit = dict(seed=key, basis="hybrid", relevance="lookup", path=[dict(id=aid, via="DIRECT", evidence=[eid])])
    return dict(status=status, hits=[hit], candidates=[key], evidence=[row], scope="test", edition="r1",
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
        result = measure(enable(rt), originals)
    print(core.canonical(result).decode())
    return int(bool(result["misses"]))


if __name__ == "__main__":
    raise SystemExit(main())
