"""Disposable public book. Keep PDF extraction in its own pinned worker."""
from copy import deepcopy
from hashlib import sha256
from itertools import batched

from neat import core, handlers
from neat.core import require
from tools.etl.hybrid import native, qualified
from tools.indexed import rendition
from tools.indexed.normalized import Adapter
from tools.indexed.reader import Reader
from .pack import ASSETS, LINKS


def _extract() -> tuple[bytes, bytes]:
    from neat.fixtures import _draw
    from tools.assets8a.inventory import inventory

    lines = [q for _, _, parts in ASSETS for q in parts]
    pdf = _draw([(f"D-{n}", [q]) for n, q in enumerate(lines, 1)])
    digest = sha256(pdf).hexdigest()
    occurrences = {}
    for window in batched(range(1, len(lines)+1), 16):
        data = inventory(pdf, "test", "r1", "games", "v1", list(window))
        require(data["sha256"] == digest and data["page_count"] == len(lines))
        for n, page in zip(window, data["pages"], strict=True):
            require((page["page"], page["label"], page["method"]) == (n, f"D-{n}", "native"))
            require([r["text"] for r in page["lines"]] == [f"Page D-{n}", lines[n-1]])
        occurrences.update({a["caption"]: a["id"] for a in data["assets"]})
    assets, n = [], 0
    for key, kind, quotes in ASSETS:
        parts = []
        for i, quote in enumerate(quotes):
            n += 1
            visual = kind in ("figure", "table")
            require((quote in occurrences) == visual)
            role = ("continuation" if i else "caption") if visual else "passage"
            parts.append(dict(page=n, label=f"D-{n}", line=2, method="native", quote=quote,
                              occurrence=occurrences.get(quote), role=role, region=None))
        assets.append(dict(key=key, kind=kind, parts=parts))
    first = {key: quotes[0] for key, _, quotes in ASSETS}
    links = [dict(source=a, target=b, relation=role, part=0, start=first[a].index(b)) for a, b, role in LINKS]
    source = dict(key="sources/test/r1/games.pdf", version="v1", sha256=digest)
    doc = dict(source=source, pages=n, assets=assets)
    return core.canonical(dict(schema="qualified/v2", scope="test", edition="r1",
                               documents=dict(games=doc), links=links)), pdf


def build(graph) -> tuple[handlers.Runtime, bytes]:
    with rendition.workers(1) as pool:
        raw, pdf = pool.submit(_extract).result()
    approved = core.decode(raw)
    ref = approved["documents"]["games"]["source"]
    digest = sha256(raw).hexdigest()
    head = dict(scope="test", edition="r1", generation=1, build=core.identify("qualified/v2", digest),
                access=dict(read=["reader", "limited"], source=["reader"]))
    head["ticket"] = core.identify("ticket", head)

    def current(who):
        require(who in head["access"]["read"])
        return deepcopy(head)

    def verify(doc):
        return doc == approved and sha256(pdf).hexdigest() == ref["sha256"]

    def original(who, requested):
        native.check(head, current(who), who)
        require(requested == ref)
        return dict(ref), pdf

    engine, index = qualified.load(graph, current, "reader", digest, lambda: raw, verify)
    counts = engine.build()
    require((counts["pages"], counts["assets"], counts["passages"]) == (19, 18, 19))
    adapter = Adapter(engine, digest, lambda: raw, verify, original)
    require(adapter.snapshot("reader") == index)
    rt = handlers.Runtime(None, "test", graph, "local", "local", indexed=Reader(adapter, clarification="v1"))
    return rt, pdf
