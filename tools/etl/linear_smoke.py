"""R01/R02/R07/R08. Authorized original readback with the local linearized profile."""
from io import BytesIO
from tempfile import TemporaryDirectory

from neat.core import canonical, require
from . import embeddings


def _probe(folder, graph):
    from . import edition_reader, editions, local_spans, pipeline, source_blocks
    from .linear_fixture import original
    from .test_local_pages import digest, source

    store = pipeline.Objects(folder)
    members, receipts, pins, originals = [], {}, [], []
    for name, edition, revision in (("guide", "r1", 2), ("atlas", "r2", 6)):
        raw = original(revision) + b"\r\n" + b"\0"*367
        ref = source(raw, name, edition)
        member = local_spans.project(raw, ref, 2, edition=edition)
        doc = member["documents"][name]
        require(doc["page_proof"]["security"] == f"standard-r{revision}" and doc["page_proof"]["padding"] == 369)
        receipts[digest(canonical(member))] = source_blocks.freeze(store, ref, len(raw), (ref, BytesIO(raw)))
        members.append(member)
        pins.append(dict(document=name, edition=edition, version=ref["version"], key="A1"))
        originals.append(raw)
    bundle = canonical(dict(schema="editions/spans-v1", scope="rig", members=members, links=[], discovery=[]))
    seal = editions.stage(store, bundle, digest(bundle), receipts, local_pages=True)
    access = {k: dict(read=["reader", "limited"], source=["reader"]) for k in receipts}
    live = editions.activate(store, graph, bundle, digest(bundle), seal, access, expected=0,
                             operator="reader", local_pages=True)
    api = edition_reader.Reader(live, lambda: ("rig", "reader"))
    denied = edition_reader.Reader(live, lambda: ("rig", "limited"))
    require(api.search(dict(targets=[dict(key="A1")], follow=False)) == dict(status="ambiguous"))
    for pin, data in zip(pins, originals, strict=True):
        reply = api.ask("What is A1 in {document} {edition} {version}?".format(**pin))
        require(reply["status"] == "sources")
        row, = reply["evidence"]
        expected = dict(pin, label="2", page=2, index=1, line=2, quote="A1: Green strip.",
                        sha256=digest(data), role="support")
        require(all(row[k] == v for k, v in expected.items()))
        token = row["locator"]
        full, suffix = api.open(token), api.open(token, "bytes=-400")
        require(full.status == 200 and b"".join(full.body) == data)
        require(suffix.status == 206 and b"".join(suffix.body) == data[-400:])
        refusal = denied.open(token)
        require(refusal.status == 404 and next(refusal.body, None) is None)
    return dict(linearized=2, physical_pages=4, pinned=2, ambiguous=1, full=2, ranges=2, denied=2)


if __name__ == "__main__":
    embeddings.initialize()
    from .hybrid.standalone import sandbox
    with TemporaryDirectory() as folder, sandbox() as graph:
        print(canonical(_probe(folder, graph)).decode())
