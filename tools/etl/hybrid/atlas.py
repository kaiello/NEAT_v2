"""R01–R04/R07/R11. Synthetic atlas downstream adapter, separate from the reader."""
from hashlib import sha256
from itertools import batched

from neat import core, handlers, query
from neat.core import require
from neat.graph import NeoGraph
from tools.assets8a import contract, portable
from tools.etl import capacity as cap, embeddings
from tools.etl.pipeline import Objects

HEAD = "HYBRID#atlas"


def _assets(build: str, pages: list[dict], labels: list[str | None],
            by_page: dict[int, str]) -> tuple[list[dict], dict[str, str | None]]:
    """Only the atlas grammar verified by capacity.assemble is eligible."""
    core._check_pages(pages, labels)
    items = {}
    for i, page in enumerate(pages):
        for text in page["lines"]:
            if text.startswith("Page "):
                continue
            caption = contract.parse(text)
            if caption:
                kind, key, continued = caption
                require(continued == (key in items) and i+1 in by_page)
            elif page["method"] == "ocr":
                kind, key = "text", text
            else:
                kind, key = "definition", text.partition(":")[0]
                require(core.matches(r"Lumet [0-9]{4}", key))
            item = items.setdefault(key, dict(key=key, kind=kind, parts=[]))
            require(item["kind"] == kind)
            item["parts"].append(dict(index=i, quote=text))

    assets = [core._asset(item, build, pages, labels, cap.DOCUMENT) for item in items.values()]
    occurrences = {p["id"]: by_page[p["page"]] if a["kind"] in ("figure", "table") else None
                   for a in assets for p in a["parts"]}
    require(set(occurrences.values()) - {None} == set(by_page.values()))
    return assets, occurrences


def _pages(store: Objects, root: dict, info: dict, original: cap.Original) -> list[dict]:
    pages = []
    for job, ref in zip(cap.tasks(store, root["plan"]), root["windows"], strict=True):
        pointer = cap._pointer(store, job, ref)
        window = portable.load(original, pointer, scope=cap.SCOPE, original=original.ref,
                               plan=cap._selection(info, job["offset"]))
        pages.extend(dict(method=p["method"], lines=[line["text"] for line in p["lines"]])
                     for p in window["pages"])
    return pages


def _build(seal: portable.Ref) -> str:
    return core.identify("synthetic-atlas-index-v1", seal, embeddings.profile())


def _head(seal: portable.Ref, projection: str) -> dict:
    head = dict(scope=cap.SCOPE, edition=cap.EDITION, build=_build(seal), generation=1, seal=seal,
                projection=projection, access=dict(read=["reader"], source=["reader"]))
    return dict(head, ticket=core.identify("ticket", head))


def current(store: Objects, who: str) -> dict:
    """This one-shot experiment has exactly one generation with one full-source reader."""
    active = store.read(HEAD)
    core.shape(active, "scope edition build generation seal projection access ticket")
    require(active == _head(active["seal"], active["projection"]))
    require(who in active["access"]["read"] and who in active["access"]["source"])
    require(store.read(cap.SEAL) == dict(generation=1, ref=active["seal"]))
    cap._read(store, active["seal"], "seal")
    return active


def stage(store: Objects, graph: NeoGraph, seal: portable.Ref) -> tuple[dict, dict, dict, dict]:
    require(store.read(HEAD) is None and store.read(cap.SEAL) == dict(generation=1, ref=seal))
    root = cap._read(store, seal, "seal")
    core.shape(root, "plan windows assets counts")
    info = cap._open(store, root["plan"])
    original = cap.Original(store, info)
    require(original.raw == cap.fixture.pdf())
    # On a complete checkpoint this replays every window, page and continuation.
    require(cap.assemble(store, root["plan"], root["windows"]) == seal)
    require(root["counts"] == dict(pages=190, printed=187, terms=1588, ocr=1,
                                   assets=102, continuations=29))
    rows = cap._read(store, root["assets"], "assets")["rows"]
    pages = _pages(store, root, info, original)
    build = _build(seal)
    assets, occurrences = _assets(build, pages, info["labels"], {r["page"]: r["id"] for r in rows})
    require(len(assets) == 1662 and len(occurrences) == 1691)
    index = dict(scope=cap.SCOPE, edition=cap.EDITION, build=build,
                 sources={cap.DOCUMENT: original.ref}, assets=assets)
    vectors = {}
    for group in batched((p for a in assets for p in a["parts"]), 128):
        result = embeddings.encode([p["quote"] for p in group])
        for part, row in zip(group, result["rows"], strict=True):
            vectors[part["id"]] = row["vector"]

    head = _head(seal, core.identify("atlas-projection", index))
    graph.prepare(index, head["ticket"], head["access"]["read"])
    require(store.read(cap.SEAL) == dict(generation=1, ref=seal))
    require(store.cas(HEAD, 0, head) and current(store, "reader") == head)
    return head, index, vectors, occurrences


def cite(store: Objects, graph: NeoGraph, head: dict, index: dict, who: str, key: str) -> list[dict]:
    """Only complete literal lookups can reopen the original. The grids have no cells."""
    require(current(store, who) == head and head["projection"] == core.identify("atlas-projection", index))
    if not any(a["key"] == key for a in index["assets"]):
        return []
    rt = handlers.Runtime(store, cap.SCOPE, graph)
    _, (asset,) = query.authorized_path(rt, head, who, index, key)
    require(current(store, who) == head)
    seal = head["seal"]
    root = cap._read(store, seal, "seal")
    rows = cap._read(store, root["assets"], "assets")["rows"]
    by_page = {r["page"]: r["id"] for r in rows}
    hits = []
    for part in asset["parts"]:
        n = part["page"]
        # The source contract requires the page occurrence even for a colocated term.
        link = cap.Link(seal=seal, page=n, occurrence=by_page.get(n))
        require(current(store, who) == head)
        raw, fragment = cap.source(store, link, grants={head["scope"]})
        require(sha256(raw).hexdigest() == index["sources"][cap.DOCUMENT]["sha256"])
        require(fragment == f"#page={n}")
        hits.append(dict(part, asset=key, kind=asset["kind"], link=link))
    require(current(store, who) == head)
    return hits
