"""R07/R11/R71. Disposable synthetic graph exercise, separate from ordinary publication."""
from base64 import b64decode
from hashlib import sha256

from neat import core, handlers
from neat.core import require
from neat.local_client import ask, open_source
from neat.store import MAX_BYTES
from tools.indexed import normalized, reader
from . import volumes
from .hybrid import native, qualified


def run(graph, store, raw: bytes, digest: str, seal: dict, original,
        probes: list[tuple[str, str, int, str]]) -> dict:
    require(probes and volumes.check(store, digest, seal) == raw)
    manifest = core.decode(raw)
    docs = manifest["documents"]
    require(manifest["schema"] == "qualified/v3" and all(0 < d["size"] <= MAX_BYTES for d in docs.values()))
    slot = "VOLUME-PROBE#" + manifest["scope"]
    assets = [a for d in docs.values() for a in d["assets"]]
    parts = sum(len(a["parts"]) for a in assets)
    pages = {(k, p["page"]) for k, d in docs.items() for a in d["assets"] for p in a["parts"]}

    def checked(ref):
        observed, pdf = original(dict(ref))
        size, = [d["size"] for d in docs.values() if d["source"] == ref]
        require(observed == ref and type(pdf) is bytes and len(pdf) == size and sha256(pdf).hexdigest() == ref["sha256"])
        return observed, pdf

    def activate(old, peer):
        expected = old["generation"] if old else 0
        grants = core.grants(dict(read=["reader", "limited", peer], source=["reader", peer]))
        head = dict(scope=manifest["scope"], edition=manifest["edition"], generation=expected+1,
                    build=core.identify("qualified/v3", digest), seal=seal, access=grants)
        head["ticket"] = core.identify("ticket", head)

        def staging(who):
            require(who == "reader" and store.read(slot) == old)
            return head

        def current(who):
            active = store.read(slot)
            native.check(head, active, who)
            return active

        def read():
            require(volumes.check(store, digest, seal) == raw)
            return raw

        def verify(doc):
            return doc == manifest

        require(volumes.stage(store, raw, digest, original, replay=True) == seal)
        engine, _ = qualified.load(graph, staging, "reader", digest, read, verify, volume=True)
        ready = engine.build()  # Includes Native.verify and exact ticket membership.
        require(ready == dict(assets=len(assets), pages=len(pages), passages=parts, visuals=0,
                              online=["fulltext", "vector"]))
        require(volumes.stage(store, raw, digest, original, replay=True) == seal)
        require(staging("reader") == head and store.cas(slot, expected, head))
        engine.read_only, engine.current = True, current
        adapter = normalized.Adapter(engine, digest, read, verify, lambda who, ref: checked(ref), volume=True)
        require(adapter.current("reader") == head)
        return handlers.Runtime(store, head["scope"], graph, "local", "local", indexed=reader.Reader(adapter)), head

    def lookup(rt, who, probe):
        key, doc, page, quote = probe
        result = ask(rt, key, who)
        require(result["status"] == "verified" and result["candidates"] == [key])
        row, = result["evidence"]
        require((row["asset"], row["document"], row["page"], row["quote"]) == probe)
        link = row["link"]
        require(row["index"] == page-1 and link.endswith(f"&page={page}#page={page}"))
        ref, pdf = checked(docs[doc]["source"])
        require(result["sources"] == {doc: {k: ref[k] for k in ("version", "sha256")}})
        for span, code, data in ((None, 200, pdf), ("bytes=5-23", 206, pdf[5:24])):
            reply = open_source(rt, link, span, who)
            require(reply["statusCode"] == code and b64decode(reply["body"], validate=True) == data)
            if span:
                require(reply["headers"]["Content-Range"] == f"bytes 5-23/{len(pdf)}")
        return link

    first, old = activate(None, "former")
    for probe in probes:
        lookup(first, "reader", probe)
    stale = lookup(first, "former", probes[0])
    second, _ = activate(old, "next")
    fresh = lookup(second, "reader", probes[0])
    require(lookup(second, "next", probes[0]) == fresh)
    require(open_source(second, stale)["statusCode"] == 404)
    for rt, who, link in ((first, "reader", stale), (second, "limited", fresh), (second, "former", fresh)):
        require(ask(rt, probes[0][0], who) == dict(status="withheld"))
        require(open_source(rt, link, "bytes=5-23", who)["statusCode"] == 404)
    return dict(assets=len(assets), indexed_pages=len(pages), passages=parts, online_pairs=2,
                searches=len(probes)+3, full=len(probes)+3, ranges=len(probes)+3, denials=7, rotations=1)
