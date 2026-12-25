"""R01/R07/R08/R11. Disposable synthetic edition, graph and streaming exercise."""
from hashlib import sha256
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from neat import core
from neat.core import require
from . import capacity, edition_fixture, edition_reader, editions, pipeline, source_blocks


def _stage(store):
    raw, pdfs = edition_fixture.fixture(large=True)
    refs = {}
    for member in core.decode(raw)["members"]:
        mid = sha256(core.canonical(member)).hexdigest()
        doc, = member["documents"].values()
        ref = doc["source"]
        refs[mid] = source_blocks.freeze(store, ref, doc["size"], edition_fixture.opened(pdfs, ref))
    return raw, editions.stage(store, raw, sha256(raw).hexdigest(), refs)


def _stream(api, locator, size, lo, hi, partial):
    span = f"bytes={lo}-{hi-1}" if partial else None
    length = hi-lo if partial else size
    digest, sample, offset, largest = sha256(), bytearray(), 0, 0
    tracemalloc.start()
    try:
        reply = api.open(locator, span)
        require(reply.status == (206 if partial else 200) and reply.headers["Content-Length"] == str(length))
        if partial:
            require(reply.headers["Content-Range"] == f"bytes {lo}-{hi-1}/{size}")
        for chunk in reply.body:
            require(type(chunk) is bytes and 0 < len(chunk) <= source_blocks.BLOCK)
            largest = max(largest, len(chunk))
            require(offset + len(chunk) <= length)
            digest.update(chunk)
            if partial:
                sample.extend(chunk)
            elif offset < hi and offset + len(chunk) > lo:
                sample.extend(chunk[max(0, lo-offset):hi-offset])
            offset += len(chunk)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    require(offset == length and len(sample) == hi-lo)
    return digest.hexdigest(), sample, peak, largest


def _empty(reply, status):
    require(reply.status == status and next(iter(reply.body), None) is None)


def _probe(store, graph, raw, seal):
    members = core.decode(raw)["members"]
    docs = [next(iter(m["documents"].values())) for m in members]
    sizes = [d["size"] for d in docs]
    require(sizes[0] > 3*1024**2 and 16*1024**2 < sizes[1] <= 20*1024**2)
    pins = [dict(key=d["assets"][0]["key"], document=next(iter(m["documents"])),
                 edition=m["edition"], version=d["source"]["version"]) for m, d in zip(members, docs, strict=True)]

    def activate(peer, expected):
        access = {sha256(core.canonical(m)).hexdigest(): dict(read=["reader", peer, "limited"],
                                                             source=["reader", peer]) for m in members}
        return editions.activate(store, graph, raw, sha256(raw).hexdigest(), seal, access,
                                 expected=expected, operator="reader")

    def verified(api, order, follow=False):
        targets = [dict(key="G2")] if follow else [pins[i] for i in order]
        result = api.search(dict(targets=targets, follow=follow))
        require(result["status"] == "verified")
        for row, i in zip(result["evidence"], order, strict=True):
            expected = dict(pins[i], page=2, index=1, label="2", sha256=docs[i]["source"]["sha256"],
                            quote=docs[i]["assets"][0]["parts"][0]["quote"])
            require(all(row[k] == v for k, v in expected.items()))
        return [row["locator"] for row in result["evidence"]]

    live = activate("former", 0)
    api = edition_reader.Reader(live, lambda: ("rig", "former"))
    guide, target = verified(api, [2, 1], follow=True)
    ordered = verified(api, [1, 0])  # Reverse the manifest order.
    for key, status in (("L1", "ambiguous"), ("G4", "abstained")):
        result = api.search(dict(targets=[dict(key=key)], follow=False))
        require(result == dict(status=status))
    peaks, largest, start = [], 0, perf_counter()
    for i, locator in zip((1, 0, 2, 1), (*ordered, guide, target), strict=True):
        size = sizes[i]
        edge = (size-1) // source_blocks.BLOCK * source_blocks.BLOCK or 32
        full, sample, p, a = _stream(api, locator, size, edge-13, edge+17, False)
        require(full == docs[i]["source"]["sha256"])
        _, observed, q, b = _stream(api, locator, size, edge-13, edge+17, True)
        require(sample == observed)
        _empty(api.open(locator, f"bytes={size}-"), 416)
        peaks.append(dict(size=size, full=p, range=q))
        largest = max(largest, a, b)
    delivery = perf_counter()-start
    retained = edition_reader.Reader(live, lambda: ("rig", "reader"))
    old, = verified(retained, [0])
    _empty(retained.open(target), 404)
    stream = api.open(target)
    require(stream.status == 200 and 0 < len(next(stream.body)) <= source_blocks.BLOCK)
    current = activate("next", 1)
    try:
        next(stream.body)
    except ValueError:
        pass
    else:
        raise ValueError("revoked stream continued")
    for denied in (api, edition_reader.Reader(current, lambda: ("rig", "former")),
                   edition_reader.Reader(current, lambda: ("rig", "limited"))):
        result = denied.search(dict(targets=[pins[1]], follow=False))
        require(result == dict(status="withheld"))
        _empty(denied.open(target), 404)
    for who in ("reader", "next"):
        fresh = edition_reader.Reader(current, lambda who=who: ("rig", who))
        _empty(fresh.open(old), 404)
        source, _ = verified(fresh, [2, 1], follow=True)
        reply = fresh.open(source, "bytes=0-4")
        require(reply.status == 206 and b"".join(reply.body) == b"%PDF-")
    return dict(sizes=sizes, verified=5, ambiguous=1, abstained=1, withheld=3, full=4, ranges=6,
                cross_block=3, invalid_ranges=4, denied_opens=6, rotations=1, interrupted=1,
                max_chunk_bytes=largest, full_range_peak_bytes=peaks, delivery_s=round(delivery, 3))


def trial():
    from tools.indexed.__main__ import launcher

    start = perf_counter()
    with TemporaryDirectory() as folder:
        store = pipeline.Objects(folder)
        with pipeline.processes(1) as pool:
            raw, seal = pool.submit(_stage, store).result()
        staged = perf_counter()
        _, parser = capacity._peaks()
        with launcher(True) as graph:
            result = _probe(store, graph, raw, seal)
        return dict(result, stage_s=round(staged-start, 3), graph_s=round(perf_counter()-staged, 3),
                    parser_peak_kib=parser, process_peak_kib=capacity._peaks()[0])


if __name__ == "__main__":
    print(core.canonical(trial()).decode())
