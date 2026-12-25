"""R01/R07/R08/R11. Synthetic local span Search, one-hop discovery and original delivery."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from neat import core
from neat.core import canonical, require
from . import embeddings


def _probe(folder, graph):
    from . import edition_reader, editions, local_spans as spans, pipeline, source_blocks
    from .test_local_pages import digest, pdf_bytes, source

    store = pipeline.Objects(folder)
    members, pins, receipts, originals, lines = [], [], {}, [], []
    for name, edition, key, color, caption in (("atlas", "r1", "A1", "Green", "Figure F3: Leaves."),
                                               ("guide", "r2", "B2", "Blue", "Figure F4: Sky.")):
        pair = [f"{key}: {color} strip.", "Second line."]
        data = pdf_bytes(lines=[["Page 1", *pair, caption], ["Page 2", "Table T8: Count."]])
        ref = source(data, name, edition)
        approval = [dict(page=1, line=4, quote=caption)] if not members else []
        member = spans.project(data, ref, 2, edition=edition, captions=approval)
        doc = member["documents"][name]
        require(doc["source"] == ref and doc["pages"] == 2 and doc["size"] == len(data))
        require([a["key"] for a in doc["assets"]] == ([key, "page-1-line-4"] if approval else [key]))
        mid = digest(canonical(member))
        receipts[mid] = source_blocks.freeze(store, ref, len(data), (ref, BytesIO(data)))
        members.append(member)
        pins.append(dict(document=name, edition=edition, key=key, version="rev-1"))
        originals.append(data)
        lines.append(pair)
    edge = dict(source=pins[0], target=pins[1])

    def activate(peer, generation, discovery):
        raw = canonical(dict(schema="editions/spans-v1", scope="rig", members=members, links=[], discovery=discovery))
        seal = editions.stage(store, raw, digest(raw), receipts, local_pages=True)
        grants = {mid: core.grants(dict(read=["reader", peer, "limited"],
                                        source=["reader", peer] + ([] if i else ["limited"])))
                  for i, mid in enumerate(receipts)}
        return editions.activate(store, graph, raw, digest(raw), seal, grants, expected=generation,
                                 operator="reader", local_pages=True)

    def client(live, who="reader"):
        return edition_reader.Reader(live, lambda: ("rig", who))

    fragments = {}
    reads = 0

    def check(api, result, status, role, order):
        nonlocal reads
        require(result["status"] == status)
        for row, i in zip(result["evidence"], order, strict=True):
            data, pair = originals[i], lines[i]
            proof = dict(pins[i], sha256=digest(data), kind="definition", quote=" ".join(pair),
                         page=1, index=0, label="1", line=2, method="native", role=role, occurrence=None)
            require(all(row[k] == v for k, v in proof.items()))
            for n, (part, text) in enumerate(zip(row["binding"]["lines"], pair, strict=True), 2):
                require((part["line"], part["start"], part["stop"]) == (n, 0, len(text)))
                require(core.matches(core.ID, part["id"]) and fragments.setdefault((i, n), part["id"]) == part["id"])
            full = api.open(row["locator"])
            tail = api.open(row["locator"], "bytes=-32")
            require(full.status == 200 and b"".join(full.body) == data)
            require(tail.status == 206 and tail.headers["Content-Range"] == f"bytes {len(data)-32}-{len(data)-1}/{len(data)}"
                    and b"".join(tail.body) == data[-32:])
            reads += 1
        return result["evidence"][0]["locator"]

    question = "What is A1 in atlas r1 rev-1?"
    first = activate("former", 0, [edge])
    for engine in first.engines.values():
        require(len(engine.pages) == 2 and all(p["page"] == 1 for p in engine.rows.values()))
        held, = [p for p in engine.pages.values() if p["page"] == 2]
        require(held["states"] == "mc" and len(held["captions"]) == 1 and "vector" not in held)
    former = client(first, "former")
    nav = dict(pins[0], key="page-1-line-4")
    selected = former.search(dict(targets=[nav], follow=False))
    require(selected["status"] == "verified")
    caption, = selected["evidence"]
    require(caption["role"] == "navigation" and caption["binding"]["kind"] == "caption-navigation"
            and caption["quote"] == "Figure F3: Leaves." and caption["region"] is caption["occurrence"] is None)
    require(former.search(dict(targets=[dict(nav, key="page-2-line-2")], follow=False))
            == dict(status="abstained"))
    old = check(former, former.ask(question), "sources", "support", [0])
    require(former.search(dict(targets=[pins[0]], follow=True)) == dict(status="abstained"))
    require(former.discover(pins[1]) == dict(status="abstained"))
    require(client(first, "limited").discover(pins[0]) == dict(status="withheld"))

    store = pipeline.Objects.existing(Path(folder))
    resumed = editions.attach(store, graph, "rig", operator="reader", local_pages=True)
    require(resumed.head == first.head and all(e.read_only for e in resumed.engines.values()))
    reader = client(resumed)
    check(reader, reader.search(dict(targets=pins[::-1], follow=False)), "verified", "passage", [1, 0])
    retained = check(reader, reader.discover(pins[0]), "discovery", "discovery", [0, 1])

    second = activate("next", 1, [])
    current = client(second)
    require(current.discover(pins[0]) == dict(status="abstained"))
    fresh = check(current, current.ask(question), "sources", "support", [0])
    restored = editions.rollback(store, graph, "rig", first.head["build"], expected=2,
                                 operator="reader", local_pages=True)
    require(restored.head["generation"] == 3 and restored.head["access"] == second.head["access"])
    replacement = client(restored, "next")
    check(replacement, replacement.discover(pins[0]), "discovery", "discovery", [0, 1])
    for api in (former, client(restored, "former"), client(restored, "limited")):
        require(api.discover(pins[0]) == dict(status="withheld"))
    for api, locator in ((former, old), (client(restored, "former"), old),
                         (client(restored), retained), (client(restored), fresh)):
        reply = api.open(locator, "bytes=-32")
        require(reply.status == 404 and next(reply.body, None) is None)
    require(len(set(fragments.values())) == 4 and reads == 8)
    return dict(originals=2, physical_pages=4, held_pages=2, caption_navigation=1, lines=4, pinned=2, ordered=1, discoveries=2, full=reads, ranges=reads,
                attachments=1, rotations=1, rollbacks=1, abstained=4, withheld=4, denied_opens=4)


if __name__ == "__main__":
    embeddings.initialize()
    from .hybrid.standalone import sandbox
    with TemporaryDirectory() as folder, sandbox() as graph:
        print(canonical(_probe(folder, graph)).decode())
