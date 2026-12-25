"""R07/R08/R17/R42/R52. Synthetic, local-only collection Search and Source checks."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import logging
from tempfile import TemporaryDirectory

from neat import core
from neat.core import require
from tools.etl import edition_reader, editions, embeddings, pipeline
from tools.etl.hybrid.standalone import sandbox
from tools.grounded import collection as grounded
from .collection_cases import FIRST, GUIDE, SECOND, SHARED, UNIQUE, grid, negatives, positives
from .contract import Review


def _pair(api, locator, pdf):
    full, part = api.open(locator), api.open(locator, "bytes=11-49")
    require(full.status == 200 and b"".join(full.body) == pdf)
    require(part.status == 206 and b"".join(part.body) == pdf[11:50])
    require(part.headers["Content-Range"] == f"bytes 11-49/{len(pdf)}")


def _deny(api, locator):
    for span in (None, "bytes=11-49"):
        reply = api.open(locator, span)
        require(reply.status == 404 and next(reply.body, None) is None)


def _witness(api, result, pin, wanted, pdfs, review):
    from . import fixture as f
    n, i, j, value, y, x = wanted
    require(result["status"] == "sources" and set(result) == {"status", "evidence"})
    row, = result["evidence"]
    doc, edition, version = [pin[k] for k in ("document", "edition", "version")]
    _, pdf = pdfs[f"sources/test/{edition}/{doc}.pdf", version]
    require(all(row[k] == v for k, v in pin.items()) and row["sha256"] == sha256(pdf).hexdigest())
    require((row["page"], row["index"], row["label"]) == (n, n-1, f"S-{n}"))
    require(row["role"] == "support" and row["part_role"] == "cell" and "link" not in row)
    require(row["key"] == ("T9" if n == 6 else "T8") and row["kind"] == "table")
    p = row["proof"]
    span = f.MERGED.get((n, i, j), (i, i+1, j, j+1))
    cell = p["cell"]
    require(p["review"] == review and p["caption"] != row["id"] and bool(p["previous"]) == (n == 5))
    require(cell["text"] == row["quote"] == value and tuple(cell["span"]) == span)
    require(tuple(cell["box"]) == (f.X[span[2]], f.Y[span[0]], f.X[span[3]], f.Y[span[1]]))
    require(row["line"] == cell["line"] == span[0]+1)
    require(p["row"]["path"] == y.split("/") and p["column"]["path"] == x.split("/"))
    require((p["row"]["position"], p["column"]["position"]) == (i, j))
    require((p["span_scope"] or {}).get("text") == (f.SPAN_RULE if (n, i, j) in f.MERGED else None))
    require((p["footnote"] or {}).get("text") == (f.NOTE if value == "22*" else None))
    require(p["condition"] == ("blue bins" if value == "22*" else None) and p["unit"] == "kg")
    require(p["state"] == ("range" if value == "30-35" else "value"))
    _pair(api, row["locator"], pdf)
    return row["locator"], cell["id"]


def _grid(api, pdfs, reviews, owner, links):
    counts, cells = Counter(), set()
    for pin, text, wanted in grid():
        reply = api.ask(text, source=pin)
        state = {None: "absent", "-": "dash", "blank": "blank"}.get(wanted[3])
        if state:
            require(reply == dict(status="abstained", disposition=state))
            counts[state] += 1
        else:
            link, cell = _witness(api, reply, pin, wanted, pdfs, reviews[owner(pin)].digest)
            links.add(link)
            cells.add(cell)
            counts["pairs"] += 1
    require(counts == dict(absent=5, blank=4, dash=4, pairs=99))
    require(len(links) == 99 and len(cells) == 93)
    return dict(counts, physical_value_cells=len(cells))


def _stricter(raw):
    doc = core.decode(raw)
    cells = doc["fragments"][0]["cells"]
    cells["r2c2"]["state"] = "blocked"
    cells["r1c3"]["state"] = "unresolved"
    memo = core.canonical(doc)
    pin = "494bf6df459fe75bbb113176bcf69700e35801784e5fc5cc40a34368b791671e"
    require(sha256(memo).hexdigest() == pin)
    return pin, memo


def _probe(store, graph, raw, approved, seal, pdfs, memos):
    from . import collection
    plan = editions.parse(raw, approved)
    ids = {(next(iter(m.index["sources"])), m.index["edition"], m.ref["version"]): k
           for k, m in plan.members.items()}

    def owner(pin):
        return ids[pin["document"], pin["edition"], pin["version"]]

    withdrawn, reads = set(), Counter()

    def approval(mid, ticket):
        digest, memo = memos[mid]

        def read():
            reads[mid] += 1
            return memo
        return Review(digest, read, lambda t, h: (t, h) == (ticket, digest) and mid not in withdrawn)

    def release(generation, peer):
        grants = {mid: core.grants(dict(read=["reader", peer, "scoped", "limited"],
                                        source=["reader", peer] + (["scoped"] if mid == owner(FIRST) else [])))
                  for mid in plan.members}
        head = dict(scope=plan.scope, generation=generation, build=approved, seal=seal, access=grants)
        head["ticket"] = core.identify("editions-ticket", head)
        seals = editions.root(store, approved, seal, raw)["seals"]
        reviews = {k: approval(k, editions._ticket(head, k, m, seals[k])["ticket"])
                   for k, m in plan.members.items()}
        live = editions.activate(store, graph, raw, approved, seal, grants, expected=generation-1,
                                 operator="reader", table_reviews=reviews)
        return live, reviews

    def client(live, reviews, who="reader"):
        base = edition_reader.Reader(live, lambda: (plan.scope, who))
        return collection.enable(grounded.enable(base), reviews=reviews)

    live, reviews = release(1, "former")
    api = client(live, reviews)
    counts, links, merged = Counter(), set(), {}
    for pin, text, expected in positives():
        result = api.ask(text, source=pin) if pin else api.ask(text)
        address = pin or GUIDE
        link, cell = _witness(api, result, address, expected, pdfs, reviews[owner(address)].digest)
        if expected[3] in ("30-35", "50"):
            require(merged.setdefault(expected[3], cell) == cell)
        counts["pairs"] += 1
        links.add(link)
    for pin, text, status in negatives():
        result = api.ask(text, source=pin) if pin else api.ask(text)
        if status == "ambiguous":
            require(set(result) == {"status", "clarification", "prompt"}
                    and result["status"] == status and result["clarification"] is True)
        elif status == "abstained":
            require(result == dict(status=status))
        else:
            require(result == dict(status="abstained", disposition=status))
        counts[status] += 1

    # The incumbent and its wrapper both retain exact original page navigation.
    for q, pages in (("Show table T9", [6]), ("Show table T8 in ledger r1 v1", [4, 5])):
        navigation = api.ask(q)
        require(navigation == api.client.ask(q) and navigation["status"] == "sources")
        require([e["page"] for e in navigation["evidence"]] == pages)
        require(all(e["part_role"] in ("caption", "continuation") for e in navigation["evidence"]))
    coverage = _grid(api, pdfs, reviews, owner, links)
    missing = client(live, {owner(FIRST): reviews[owner(FIRST)]})
    require(missing.ask(SHARED)["status"] == "ambiguous")
    require(missing.ask(UNIQUE) == dict(status="withheld"))
    pinned = dict(question=SHARED, source=FIRST)
    require(api.search(pinned) == api.ask(SHARED, source=FIRST))
    link = api.search(pinned)["evidence"][0]["locator"]
    require(api.ask(SHARED, source=dict(FIRST, version="v2")) == dict(status="abstained"))
    require(api.ask(SHARED, source=dict(edition="r1")) == dict(status="withheld"))
    require(api.search(dict(pinned, review=True)) == dict(status="withheld"))
    scoped = client(live, reviews, "scoped")
    before = reads.copy()
    require(scoped.ask(SHARED) == scoped.ask(SHARED, source=SECOND) == dict(status="withheld"))
    require(reads == before)
    require(scoped.search(pinned)["status"] == "sources")
    require(set(reads-before) == {owner(FIRST)})
    _deny(scoped, link)
    _deny(client(live, reviews, "limited"), link)
    _deny(api, link[:-1]+("0" if link[-1] != "0" else "1"))
    require(api.open(link, "bytes=99999999-").status == 416)
    different = dict(reviews)
    different[owner(FIRST)] = replace(reviews[owner(FIRST)], read=lambda: b"{}")
    _deny(client(live, different), link)

    resumed = editions.attach(store, graph, plan.scope, "reader")
    attached = client(resumed, reviews)
    require(attached.search(pinned) == api.search(pinned))
    require(all(e.read_only for e in resumed.engines.values()))
    original = pdfs["sources/test/r1/ledger.pdf", "v1"][1]
    _pair(attached, link, original)
    inflight = attached.open(link, "bytes=-8")
    require(inflight.status == 206)
    withdrawn.update(reviews)
    try:
        next(inflight.body)
    except ValueError:
        pass
    else:
        raise ValueError("source survived review withdrawal")
    require(attached.search(pinned) == dict(status="withheld"))
    for issued in links:
        _deny(api, issued)
    # A withdrawn review must stop the next writer before the head changes.
    try:
        release(2, "next")
    except ValueError:
        require(store.read("EDITIONS#"+plan.scope) == live.head)
    else:
        raise ValueError("unexpected activation")
    withdrawn.clear()
    page = api.search(dict(targets=[dict(FIRST, key="T8")], follow=False))
    require(page["status"] == "verified" and [p["page"] for p in page["evidence"]] == [4, 5])
    for p in page["evidence"]:
        _pair(api, p["locator"], original)
    former = client(live, reviews, "former")
    prior = former.search(pinned)["evidence"][0]["locator"]
    memos[owner(SECOND)] = _stricter(memos[owner(SECOND)][1])
    current, new = release(2, "next")
    next_api = client(current, new)
    require(next_api.search(pinned)["status"] == "sources")
    require(next_api.ask(SHARED, source=SECOND) == dict(status="abstained", disposition="blocked"))
    require(next_api.ask("XY T8 | X Dry (kg)/Low in kg | Y West/Lime", source=SECOND)
            == dict(status="abstained", disposition="unresolved"))
    require(next_api.ask(SHARED)["status"] == "ambiguous")
    for issued in links:
        _deny(next_api, issued)
    _deny(former, prior)
    _deny(client(current, new, "former"), prior)
    require(former.search(pinned) == dict(status="withheld"))
    return dict(counts, grid=coverage, blocked=1, unresolved=1, distinct=len(links), withdrawn=len(links), rotated=len(links),
                page_pairs=2, attach_pairs=1, originals=len(plan.members))


def run():
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    embeddings.initialize()
    from . import collection_fixture
    with TemporaryDirectory() as folder:
        store = pipeline.Objects(folder)
        staged = collection_fixture.stage(store)
        with sandbox() as graph:
            return _probe(store, graph, *staged)


if __name__ == "__main__":
    print(core.canonical(run()).decode())
