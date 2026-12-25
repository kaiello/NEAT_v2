"""R04/R07/R08/R11/R17. Disposable local collection search, restart and rollback."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from neat import core
from neat.core import require
from . import edition_fixture, edition_reader, editions, pipeline, source_blocks
from .hybrid import native


def _stage(store):
    raw, pdfs = edition_fixture.fixture()
    plan, receipts = core.decode(raw), {}
    for member in plan["members"]:
        mid = sha256(core.canonical(member)).hexdigest()
        doc, = member["documents"].values()
        ref = doc["source"]
        receipts[mid] = source_blocks.freeze(store, ref, doc["size"], edition_fixture.opened(pdfs, ref))
    return [(data, editions.stage(store, data, sha256(data).hexdigest(), receipts))
            for data in (raw, core.canonical(dict(plan, links=[])))]


def _reopen(api, locator, pdf):
    full = api.open(locator)
    require(full.status == 200 and full.headers["Content-Length"] == str(len(pdf)))
    digest, offset = sha256(), 0
    for chunk in full.body:
        require(0 < len(chunk) <= source_blocks.BLOCK and chunk == pdf[offset:offset+len(chunk)])
        digest.update(chunk)
        offset += len(chunk)
    require(offset == len(pdf) and digest.digest() == sha256(pdf).digest())
    part = api.open(locator, "bytes=17-40")
    require(part.status == 206 and part.headers["Content-Range"] == f"bytes 17-40/{len(pdf)}"
            and b"".join(part.body) == pdf[17:41])


def _probe(folder, store, graph, staged):
    raw, pdfs = edition_fixture.fixture()
    require(staged[0][0] == raw)
    counts, times, expected, pins, members = Counter(), [], {}, {}, {}
    for member in core.decode(raw)["members"]:
        edition = member["edition"]
        members[sha256(core.canonical(member)).hexdigest()] = edition
        (name, doc), = member["documents"].items()
        ref = doc["source"]
        for asset in doc["assets"]:
            tag = edition, asset["key"]
            pins[tag] = dict(document=name, edition=edition, version=ref["version"], key=asset["key"])
            anchor, = asset["parts"]
            expected[tag] = dict(pins[tag], page=2, index=1, label="2", line=anchor["line"],
                                 quote=anchor["quote"], sha256=ref["sha256"])

    def activate(i, peer):
        data, seal = staged[i]
        access = {mid: dict(read=["reader", peer, "limited", "scoped"],
                            source=["reader", peer] + (["scoped"] if ed == "r1" else []))
                  for mid, ed in members.items()}
        return editions.activate(store, graph, data, sha256(data).hexdigest(), seal, access,
                                 expected=i, operator="reader")

    def client(live, actor="reader"):
        return edition_reader.Reader(live, lambda: ("rig", actor))

    def stale(api, locator):
        reply = api.open(locator, "bytes=1-9")
        require(reply.status == 404 and next(reply.body, None) is None)
        counts["denied_opens"] += 1

    blue, green, red, link = ("r1", "L1"), ("r2", "L1"), ("r3", "G3"), ("r3", "G2")
    find = "Which definition mentions the green strip?"
    pinned = "What is L1 in atlas r1 printing-1?"
    follow = "What does G2 refer to?"
    lane = native.Native._lane

    def ask(api, question, *tags, status=None):
        calls = []

        def measured(engine, tx, name, value):
            calls.append((engine.head["edition"], name))
            return lane(engine, tx, name, value)

        with patch.object(native.Native, "_lane", measured):
            start = perf_counter()
            result = api.ask(question)
            times.append(1000 * (perf_counter()-start))
        counts.update(name for _, name in calls)
        if api.session()[1] == "scoped":
            require(all(ed == "r1" for ed, _ in calls))
            counts["scoped_lanes"] += len(calls)
        if status:
            counts[status] += 1
            if status == "ambiguous":
                require(result["status"] == status and result["clarification"] is True and not result.get("evidence"))
                require(sorted(result["options"], key=core.canonical) == sorted((pins[blue], pins[green]), key=core.canonical))
            else:
                require(result == dict(status=status) and (status != "withheld" or not calls))
            return
        require(tags and result["status"] in ("verified", "sources"))
        if question == find:
            require({name for _, name in calls} == {"fulltext", "vector"})
        for row, tag in zip(result["evidence"], tags, strict=True):
            require(all(row[k] == v for k, v in expected[tag].items()))
            ref, pdf = pdfs[f"sources/rig/{row['edition']}/{row['document']}.pdf", row["version"]]
            require(row["sha256"] == ref["sha256"] == sha256(pdf).hexdigest())
            _reopen(api, row["locator"], pdf)
            counts["readback_pairs"] += 1
        counts["supported"] += 1
        return result["evidence"][0]["locator"]

    first = activate(0, "former")
    former = client(first, "former")
    old = ask(former, find, green)
    start = perf_counter()
    store = pipeline.Objects.existing(Path(folder))
    with patch.object(graph, "prepare", side_effect=AssertionError("unexpected preparation")), \
            patch.object(store, "cas", side_effect=AssertionError("unexpected activation")):
        resumed = editions.attach(store, graph, "rig", operator="reader")
    restart_ms = 1000 * (perf_counter()-start)
    require(resumed.head == first.head and all(e.read_only for e in resumed.engines.values()))
    reader = client(resumed)
    ask(reader, "Which definition is about a red strip?", red)
    ask(reader, "Show the definition about the green strip and show the definition about the red strip", green, red)
    ask(reader, "What is L1?", status="ambiguous")
    ask(client(resumed, "scoped"), pinned, blue)
    ask(client(resumed, "limited"), find, status="withheld")
    prior = ask(reader, follow, link, green)
    for text in ("Show the definition about a violet strip", "Explain figure L1"):
        ask(reader, text, status="abstained")
    second = activate(1, "next")
    current = client(second)
    ask(current, follow, status="abstained")
    for api in (former, client(second, "former"), reader):
        ask(api, find, status="withheld")
    stale(former, old)
    stale(current, prior)
    recent = ask(current, find, green)
    restored = editions.rollback(store, graph, "rig", sha256(raw).hexdigest(), expected=2, operator="reader")
    require(restored.head["generation"] == 3 and restored.raw == raw and restored.head["access"] == second.head["access"])
    ask(client(restored, "former"), find, status="withheld")
    ask(current, find, status="withheld")
    ask(client(restored, "next"), follow, link, green)
    retained = client(restored)
    stale(retained, prior)
    stale(retained, recent)
    ask(retained, pinned, blue)
    return dict(counts, questions=len(times), rotations=1, rollbacks=1, generation=3, restart_ms=round(restart_ms, 2),
                median_search_ms=round(median(times), 2), max_search_ms=round(max(times), 2))


def trial():
    from tools.indexed.__main__ import launcher

    with TemporaryDirectory() as folder:
        store = pipeline.Objects(folder)
        with pipeline.processes(1) as pool:
            staged = pool.submit(_stage, store).result()
        with launcher(True) as graph:
            return _probe(folder, store, graph, staged)


if __name__ == "__main__":
    print(core.canonical(trial()).decode())
