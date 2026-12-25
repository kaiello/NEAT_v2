"""R01/R07/R08/R11. Disposable synthetic local PDF collection and original delivery."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from neat.core import canonical, grants, identify, require
from . import embeddings


def _probe(folder, graph, *, r6=False):
    from . import edition_reader, editions, pipeline, source_blocks
    from .test_local_pages import fixture

    store = pipeline.Objects(folder)
    padding = b"\r\n" + b"\0"*367 if r6 else b"\x00 \t\r\n\x00"
    pins = [dict(key=key, document=name, edition=edition, version="rev-1")
            for key, name, edition in (("A1", "atlas", "r1"), ("B2", "guide", "r2"))]
    members, pdfs, receipts, expected = [], [], {}, []
    for pin, options in zip(pins, (dict(padding=padding), dict(security="allowed")), strict=True):
        key, name, edition = pin["key"], pin["document"], pin["edition"]
        if r6 and "padding" in options:
            from .test_local_r6 import member as fresh_r6
            member, pdf = fresh_r6(padding)
            security = "standard-r6"
        else:
            member, pdf = fixture(key=key, document=name, edition=edition, **options)
            security = "plain" if "padding" in options else "standard-r3"
        mid = sha256(canonical(member)).hexdigest()
        doc = member["documents"][name]
        ref = dict(key=f"sources/{member['scope']}/{edition}/{name}.pdf", version="rev-1", sha256=sha256(pdf).hexdigest())
        require(doc["source"] == ref and doc["size"] == len(pdf) and doc["pages"] == 2)
        require(doc["page_proof"] == dict(schema="local-pages/v1", quarantined=0,
                padding=len(options.get("padding", b"")), security=security))
        receipts[mid] = source_blocks.freeze(store, doc["source"], len(pdf), (ref, BytesIO(pdf)))
        aid = identify("asset", identify("qualified/v3", mid), name, key, "definition")
        part = dict(page=2, label="2", method="native", line=2, quote=f"{key}: Green strip.",
                    role="passage", occurrence=None, region=None)
        expected.append(dict(pin, **part, index=1, sha256=ref["sha256"], kind="definition",
                             asset_id=aid, id=identify("qualified-segment", aid, part)))
        members.append(member)
        pdfs.append(pdf)
    require(pdfs[0].endswith(padding) and len(receipts) == 2)
    scope = members[0]["scope"]
    raw = canonical(dict(schema="editions/v1", scope=scope, members=members, links=[]))
    digest = sha256(raw).hexdigest()
    seal = editions.stage(store, raw, digest, receipts, local_pages=True)

    def activate(peer, generation):
        access = {mid: grants(dict(read=["reader", "limited", peer], source=["reader", peer])) for mid in receipts}
        live = editions.activate(store, graph, raw, digest, seal, access, expected=generation,
                                 operator="reader", local_pages=True)
        require(live.raw == raw and live.head["generation"] == generation+1 and live.head["access"] == access)
        require(live.head["build"] == digest and live.head["seal"] == seal and live.engines.keys() == receipts.keys())
        return live

    def client(live, who):
        return edition_reader.Reader(live, lambda: (scope, who))

    crossings = 0

    def read(api, order):
        nonlocal crossings
        if len(order) == 1:
            result = api.ask("What is {key} in {document} {edition} {version}?".format(**pins[order[0]]))
            require(result["status"] == "sources")
        else:
            result = api.search(dict(targets=[pins[i] for i in order], follow=False))
            require(result["status"] == "verified")
        for row, i in zip(result["evidence"], order, strict=True):
            proof = dict(expected[i])
            if len(order) == 1:
                proof.update(role="support", part_role="passage")
            require(all(row[k] == v for k, v in proof.items()))
            pdf, token = pdfs[i], row["locator"]
            full, tail = api.open(token), api.open(token, "bytes=-32")
            require(full.status == 200 and full.headers["Content-Length"] == str(len(pdf)) and b"".join(full.body) == pdf)
            require(tail.status == 206 and tail.headers["Content-Range"] == f"bytes {len(pdf)-32}-{len(pdf)-1}/{len(pdf)}"
                    and b"".join(tail.body) == pdf[-32:])
            if r6 and i == 0:
                boundary = api.open(token, "bytes=-400")
                require(boundary.status == 206 and b"".join(boundary.body) == pdf[-400:])
                crossings += 1
        return result["evidence"][0]["locator"]

    first = activate("former", 0)
    former = client(first, "former")
    old = read(former, [0])
    read(former, [1])
    store = pipeline.Objects.existing(Path(folder))
    resumed = editions.attach(store, graph, scope, operator="reader", local_pages=True)
    require(resumed.head == first.head and all(e.read_only for e in resumed.engines.values()))
    retained = read(client(resumed, "reader"), [1, 0])
    second = activate("next", 1)
    require(second.head["ticket"] != first.head["ticket"])
    reader = client(second, "reader")
    fresh = read(reader, [0])
    read(client(second, "next"), [1])
    for api, locator in ((former, old), (client(second, "former"), old), (client(second, "limited"), fresh)):
        require(api.ask("What is A1 in atlas r1 rev-1?") == dict(status="withheld"))
        reply = api.open(locator, "bytes=-32")
        require(reply.status == 404 and next(reply.body, None) is None)
    stale = reader.open(retained)
    require(stale.status == 404 and next(stale.body, None) is None)
    counts = dict(originals=2, pages=4, quarantined=0, pinned=4, ordered=1, full=6, ranges=6,
                  attachments=1, rotations=1, withheld=3, denied_opens=4)
    if r6:
        require(crossings == 3)
        counts.update(standard_r6=1, ranges=6+crossings, terminal_crossings=crossings)
    return counts


if __name__ == "__main__":
    embeddings.initialize()
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--r6", action="store_true", help="use a fresh permitted Standard R6 original")
    args = parser.parse_args()
    from .hybrid.standalone import sandbox
    with TemporaryDirectory() as folder, sandbox() as graph:
        print(canonical(_probe(folder, graph, r6=args.r6)).decode())
