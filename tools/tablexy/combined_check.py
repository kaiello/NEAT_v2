"""R07/R08/R17/R42/R52. Synthetic collection with printed pointer cells and an unresolved continuation."""
from collections import Counter
from hashlib import sha256
import logging
from tempfile import TemporaryDirectory
from unittest.mock import patch

from neat import core
from neat.core import require
from tools.etl import edition_fixture, edition_reader, editions, embeddings, pipeline, source_blocks
from tools.grounded import collection as grounded
from tools.grounded import collection_check as grounded_case, wrapped_check as wrapped
from . import collection, collection_check, collection_fixture as table_case
from .collection_cases import FIRST, GUIDE, SHARED, UNIQUE
from .contract import Review

FULL = "bf7628d73ee8a93fb512c9aa08b6e0ddab0f452f1491096942599a0323a5a760"
DIRECT = "39d08a79582f1138c686d64596f76af69b58acc2e18f8b2f451e64d26561693b"
REVIEWS = {
    "7a0b28d56fd331d2ef71ff2289b41ef3a9a752efdaaf829de406b10b35a854a2":
        "9c828b1e1db52fb086081067090d7a6a2fb6f50e072c26e24a0db8ef8066eee3",
    "0a78e8b955610cbc255d70f8aad7f54d0f2bffa7d09ce0a36f855e5fbb31fc16":
        "d6d551c29b0844291fc8643a2e1ef81230da95ee8bc8ce8105b79442a722712d",
}


def digest(data):
    return sha256(data).hexdigest()


def _books(store):
    from tools.tablexy import fixture as f
    text, _, _, files, *_ = grounded_case._stage(store, wrapped.BOOKS, wrapped.PDF, wrapped.LINKS)
    bundle = core.decode(text)
    bundle["scope"] = "test"
    pdfs = {}
    for book in bundle["members"]:
        book["scope"] = "test"
        doc, = book["documents"].values()
        ref = doc["source"]
        ref["key"] = ref["key"].replace("sources/rig/", "sources/test/")
        pdfs[ref["key"], ref["version"]] = ref, files[book["edition"]]
    good, ref, pdf = table_case._member(*table_case._BOOKS[0])
    bundle["members"].append(good)
    pdfs[ref["key"], ref["version"]] = ref, pdf
    zones, names, rows = f.DATA[6]
    new = (zones, names, (("(See J4)", *rows[0][1:]), *rows[1:]))
    declared = [["(See J4)", *f.DECLARED[6][0][1:]], *f.DECLARED[6][1:]]
    with (patch.dict(f.CAP, {5: "Table T8 (continued): (See J4.)"}),
          patch.dict(f.DATA, {6: new}), patch.dict(f.DECLARED, {6: declared})):
        second, ref, pdf = table_case._member(*table_case._BOOKS[2])
        bundle["members"].append(second)
        pdfs[ref["key"], ref["version"]] = ref, pdf
        raw = core.canonical(bundle)
        plan = editions.parse(raw, FULL)
        memos = {mid: table_case._memo(m, False if "ledger" in m.index["sources"] else "punctuated")
                 for mid, m in plan.members.items() if m.index["edition"] == "r1"}
    require({m: digest(raw) for m, raw in memos.items()} == REVIEWS)
    return bundle, pdfs, memos


def _stage(store, raw, approved, pdfs):
    plan = editions.parse(raw, approved)
    receipts = {k: source_blocks.freeze(store, m.ref, m.size, edition_fixture.opened(pdfs, m.ref))
                for k, m in plan.members.items()}
    return editions.stage(store, raw, approved, receipts)


def _trial(store, graph):
    bundle, pdfs, memos = _books(store)
    raw = core.canonical(bundle)
    seal = _stage(store, raw, FULL, pdfs)
    plan = editions.parse(raw, FULL)
    mids = {next(iter(m.index["sources"])): k for k, m in plan.members.items()}
    require(set(mids) == {"ledger", "guide", "index", "plants"})
    withdrawn = set()

    def issue(generation, data, approved, root, peer, *, rollback=False):
        grants = {mid: core.grants(dict(read=["reader", peer, "partial"],
                                        source=["reader", peer] + (["partial"] if name != "plants" else [])))
                  for name, mid in mids.items()}
        head = dict(scope="test", generation=generation, build=approved, seal=root, access=grants)
        head["ticket"] = core.identify("editions-ticket", head)
        seals = editions.root(store, approved, root, data)["seals"]
        reviews = {}
        for k, memo in memos.items():
            ticket = editions._ticket(head, k, plan.members[k], seals[k])["ticket"]
            reviews[k] = Review(REVIEWS[k], lambda m=memo: m, lambda t, d, key=k, pin=ticket:
                                key not in withdrawn and (t, d) == (pin, REVIEWS[key]))
        if rollback:
            live = editions.rollback(store, graph, "test", approved, expected=generation-1,
                                     operator="reader", table_reviews=reviews)
        else:
            live = editions.activate(store, graph, data, approved, root, grants, expected=generation-1,
                                     operator="reader", table_reviews=reviews)
        require(live.head == head)
        return live, reviews

    def bind(live, reviews, who="reader"):
        reader = edition_reader.Reader(live, lambda: ("test", who))
        return collection.enable(grounded.enable(reader), reviews=reviews)

    first, reviews = issue(1, raw, FULL, seal, "former")
    api = bind(first, reviews)
    partial, former = (bind(first, reviews, who) for who in ("partial", "former"))
    # Both a wrapped cell instruction and a continuation instruction have
    # exact approved anchors. Neither is a terminal factual witness.
    counts, failures = Counter(), []
    for kind, text in (("cell", UNIQUE), ("continuation", "XY T8 | X Dry (kg)/Ready | Y Delta/Elm")):
        reply = api.ask(text, source=GUIDE)
        counts["guarded"] += 1
        if reply != dict(status="abstained"):
            for row in reply.get("evidence", []):
                collection_check._pair(api, row["locator"], pdfs["sources/test/r1/guide.pdf", "v1"][1])
            failures.append((kind, reply["status"], len(reply.get("evidence", []))))
    if failures:
        raise ValueError(core.canonical(failures).decode())

    # The rejected T8 must not break the tie against a usable T8.
    ambiguous = api.ask(SHARED)
    require(ambiguous["status"] == "ambiguous" and ambiguous["clarification"] and "evidence" not in ambiguous)
    require(partial.ask(SHARED) == dict(status="withheld"))
    require(api.ask("Show table T8 in guide r1 v1") == dict(status="abstained"))
    require(api.ask("What is D2?") == api.ask("What does D5 refer to?") == dict(status="abstained"))
    follow = "What does D6 refer to?"
    require(partial.ask(follow) == dict(status="withheld"))
    require(api.ask("Show the value in table T8") == dict(status="abstained"))

    def deny(reader, locator):
        collection_check._deny(reader, locator)
        counts["denied_pairs"] += 1

    def cell(reader, address=FIRST):
        if address == FIRST:
            text, truth = SHARED, (4, 2, 2, "12", "West/Lime", "Dry (kg)/Low")
        else:
            text = "XY T9 | X Dry (kg)/High | Y Bay/Birch"
            truth = (6, 2, 3, "19", "Bay/Birch", "Dry (kg)/High")
        reply = reader.search(dict(question=text, source=address))
        link, _ = collection_check._witness(reader, reply, address, truth, pdfs, REVIEWS[mids[address["document"]]])
        counts["cell_pairs"] += 1
        return link

    def linked(reader):
        answer = reader.ask(follow)
        require(answer["status"] == "sources")
        locators = []
        for row, (name, edition, version, key, n, quote) in zip(answer["evidence"], (
                ("index", "s1", "v7", "D6", 4, "D6: See J4 in plants s2 v8."),
                ("plants", "s2", "v8", "J4", 1, "J4. (Seed packets.)")), strict=True):
            ref, pdf = pdfs[f"sources/test/{edition}/{name}.pdf", version]
            require((row["document"], row["edition"], row["version"], row["key"], row["page"],
                     row["quote"], row["sha256"], row["role"]) ==
                    (name, edition, version, key, n, quote, ref["sha256"], "support"))
            collection_check._pair(reader, row["locator"], pdf)
            locators.append(row["locator"])
            counts["linked_pairs"] += 1
        return locators

    link = cell(api)
    neighbor = cell(api, GUIDE)
    cell(partial)
    prior = cell(former)
    original = linked(api)
    deny(partial, original[1])
    nav = api.search(dict(targets=[dict(GUIDE, key="T8")], follow=False))
    require(nav["status"] == "verified")
    require([(r["page"], r["role"]) for r in nav["evidence"]] == [(4, "caption"), (5, "continuation")])
    for part in nav["evidence"]:
        collection_check._pair(api, part["locator"], pdfs["sources/test/r1/guide.pdf", "v1"][1])
    withdrawn.add(mids["ledger"])
    require(api.ask(SHARED, source=FIRST) == dict(status="withheld"))
    deny(api, link)
    require(linked(api) == original and cell(api, GUIDE) == neighbor)
    withdrawn.clear()

    change = core.canonical(dict(bundle, links=[]))
    second_seal = _stage(store, change, DIRECT, pdfs)
    second, current = issue(2, change, DIRECT, second_seal, "next")
    updated = bind(second, current)
    require(updated.ask(follow) == dict(status="abstained"))
    replacement = cell(updated)
    for retired in (link, neighbor, prior, *original):
        deny(updated, retired)
    # No stale approval may authorize a new generation over the same originals.
    require(bind(second, reviews).ask(SHARED, source=FIRST) == dict(status="withheld"))
    restored, fresh = issue(3, raw, FULL, seal, "next", rollback=True)
    attached = editions.attach(store, graph, "test", "reader")
    require(attached.head == restored.head and all(e.read_only for e in attached.engines.values()))
    final = bind(attached, fresh)
    require(cell(final) not in (link, replacement) and set(linked(final)).isdisjoint(original))
    require(final.ask(UNIQUE, source=GUIDE) == dict(status="abstained"))
    for retired in (link, neighbor, prior, replacement, *original):
        deny(final, retired)
    require(bind(attached, fresh, "former").ask(SHARED, source=FIRST) == dict(status="withheld"))
    require(counts == dict(guarded=2, cell_pairs=7, linked_pairs=6, denied_pairs=13))
    return dict(counts, originals=len(mids), page_pairs=len(nav["evidence"]),
                replacement=1, rollback=1, attachment=1)


def run():
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    embeddings.initialize()
    from tools.etl.hybrid.standalone import sandbox
    with TemporaryDirectory() as folder, sandbox() as graph:
        return _trial(pipeline.Objects(folder), graph)


if __name__ == "__main__":
    print(core.canonical(run()).decode())
