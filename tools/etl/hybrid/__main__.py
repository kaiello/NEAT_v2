"""Offline synthetic retrieval comparison. No corpus paths, hosted providers or remote URIs."""
import argparse
from base64 import b64decode
from collections import defaultdict
from functools import partial
from hashlib import sha256
import logging
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from neat import connection, core, evidence, handlers
from neat.core import require
from neat.local_client import open_source
from tools.etl import embeddings, pipeline as etl, release
from tools.etl.__main__ import _ingest
from . import bench, visual
from .test_search import AMBIGUOUS, PROBES, REFUSE, SUPPORT, truth


def _pins(head):
    return dict(edition=head["edition"], generation=head["generation"])


def _denied(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise ValueError("expected denial")


def _rankings(engine, graph_vote):
    pins = _pins(engine.head)
    samples, times, misses = defaultdict(list), defaultdict(list), defaultdict(list)
    end_to_end = []
    # Warm model sessions and query plans once. Keep query execution out of index timing.
    engine.compare("reader", "synthetic rehearsal", graph_vote=graph_vote, **pins)
    for i, (question, key) in enumerate(PROBES, 1):
        start = perf_counter()
        results = engine.compare("reader", question, graph_vote=graph_vote, **pins)
        end_to_end.append((perf_counter()-start)*1000)
        if not key:
            continue  # Unrelated negative is a delivery check, never a recall success.
        for op in ("fusion", "graph_increment"):
            if op in results.milliseconds:
                times[op].append(results.milliseconds[op])
        for lane, order in results.ranks.items():
            target = key
            if lane == "visual":
                if key not in ("F21A", "F21B", "I8", "T7", "Q4"):
                    continue
                part = -1 if question in ("locking pin", "square tile reverse") else 0
                target = truth(key, pins["edition"])[part][:2]
            rank = order.index(target)+1 if target in order else 0
            samples[lane].append(rank)
            times[lane].append(results.milliseconds[lane])
            if not 1 <= rank <= 3:
                misses[lane].append(i)
    metrics = {k: dict(n=len(r), top1=r.count(1), top3=len(r)-len(misses[k]), misses=misses[k],
                       median_ms=round(median(times[k]), 3)) for k, r in samples.items()}
    costs = {op: round(median(t), 3) for op, t in times.items() if op not in samples}
    return dict(lanes=metrics, comparison_median_ms=round(median(end_to_end), 3),
                stage_median_ms=costs, discovery_k=3, evidence_shortlist=evidence.LIMIT)


def _delivery(rt, engine):
    pins = _pins(engine.head)
    edition = pins["edition"]
    originals = etl._fixture(edition)
    reads = 0
    for question, chain in SUPPORT:
        result = bench.retrieve(rt, engine, "reader", question, **pins)
        require(result["status"] in ("verified", "sources", "candidates")
                and result["candidates"] == [chain[0]] and result["scope"] == etl.SCOPE
                and result["build"] == engine.head["build"] and _pins(result) == pins)
        expected = [(key, part) for key in chain for part in truth(key, edition)]
        for item, (key, (doc, page, label, line, quote)) in zip(result["evidence"], expected, strict=True):
            require((item["asset"], item["document"], item["page"], item["label"], item["line"],
                     item["quote"]) == (key, doc, page, label, line, quote))
            require(item["method"] == ("ocr" if key == "status flag" else "native"))
            require(item["link"].endswith(f"#page={page}"))
            if key == "T7" and line > 2:
                require(item["cells"] == quote.rsplit(" ", 1))
            raw = originals[doc][0]
            digest = sha256(raw).hexdigest()
            require(result["sources"][doc] == dict(version=digest, sha256=digest))
            response = open_source(rt, item["link"])
            require(response["statusCode"] == 200 and b64decode(response["body"], validate=True) == raw)
            reads += 1
        if len(chain) == 2:
            via = "REFERENCES" if chain[1] == "F21A" else "SEE_ALSO"
            require([a["via"] for a in result["path"]] == ["DIRECT", via])
    for question in REFUSE:
        require(bench.retrieve(rt, engine, "reader", question, **pins) == dict(status="abstained"))
    for question in AMBIGUOUS:
        answer = bench.retrieve(rt, engine, "reader", question, **pins)
        require(answer == dict(status="ambiguous", candidates=["F21A", "F21B"]))
    return dict(supported=len(SUPPORT), ambiguous=len(AMBIGUOUS), abstained=len(REFUSE), reopened=reads)


def _small(graph, with_visual, graph_vote):
    reports = []
    with TemporaryDirectory() as folder:
        rt = release.runtime(etl.Objects(folder), graph)
        encoder = visual.Visual() if with_visual else None
        previous = None
        for g, (run, edition) in enumerate((("first", "r1"), ("second", "r2"))):
            row = _ingest(rt.store, run, edition, g, 2, True)
            release.publish(rt, run, row["sha256"], g, encoder=encoder)  # Synthetic test decision only.
            if previous:
                _denied(previous.compare, "reader", "T7", **_pins(previous.head))
                require(open_source(rt, old)["statusCode"] == 404)
            engine = bench.stage(rt, run, encoder)
            counts = engine.verify()
            require((counts["assets"], counts["passages"], counts["visuals"]) ==
                    (13, 17, 6 if with_visual else 0))
            pins = _pins(engine.head)
            _denied(engine.compare, "limited", "T7", **pins)
            _denied(engine.compare, "missing", "T7", **pins)
            _denied(engine.compare, "reader", "T7", edition="other", generation=g+1)
            _denied(engine.compare, "reader", "T7", edition=edition, generation=g)
            report = _rankings(engine, graph_vote)
            report.update(_delivery(rt, engine), **counts, **pins)
            reports.append(report)
            old = bench.retrieve(rt, engine, "reader", "T7", **pins)["evidence"][0]["link"]
            previous = engine
        handlers.index(dict(build=engine.head["build"], expected=2, access=dict(read=[], source=[])),
                       None, runtime=rt)
        _denied(engine.compare, "reader", "T7", **pins)
        require(open_source(rt, old)["statusCode"] == 404)
    return dict(editions=reports, revoked=True, obsolete=True)


def _large(graph):
    from tools.etl import capacity as cap
    from . import atlas
    from .test_atlas import ATLAS, TILES

    with TemporaryDirectory() as folder:
        store = etl.Objects(folder)
        pin = cap.plan(store)
        with etl.processes(2) as pool:
            refs = list(pool.map(partial(cap.worker, context=None, store=store), cap.tasks(store, pin)))
        seal = cap.assemble(store, pin, refs)
        engine, index = atlas.stage(store, graph, seal)
        head = engine.head
        report = engine.verify()
        require((report["pages"], report["passages"], report["assets"]) == (190, 1691, 1662))
        _denied(engine.compare, "missing", "F5", **_pins(head))
        reads = 0
        ranks = defaultdict(list)
        for key, (kind, expected) in ATLAS.items():
            result = engine.compare("reader", key, **_pins(head))
            for lane, order in result.ranks.items():
                ranks[lane].append(key in order[:3])
            require(result.ranks["hybrid"][0] == key)
            rows = atlas.cite(store, graph, head, index, "reader", key)
            require([(r["page"], r["label"]) for r in rows] == expected)
            for r in rows:
                require(r["kind"] == kind and r["asset"] == key and r["document"] == cap.DOCUMENT)
                require(r["link"]["seal"] == seal and r["link"]["page"] == r["page"])
                if kind in ("figure", "table"):
                    row = engine.rows[head["ticket"] + ":" + r["id"]]
                    require(r["link"]["occurrence"] == row["occurrence"])
                    require(r["quote"] == cap.fixture.captions()[r["page"]])
                elif kind == "definition":
                    require(r["quote"] in cap.fixture.terms(r["page"]) and r["quote"].startswith(key + ":"))
                else:
                    require(r["quote"] == "SAMPLE ATLAS")
                reads += 1
        tiles = defaultdict(int)
        for text, target in TILES:
            results = engine.compare("reader", text, **_pins(head))
            for lane, order in results.ranks.items():
                tiles[lane] += int(target in order[:3])
        for missing in ("F63", "T11 cell 4", "Lumet 1589"):
            require(not atlas.cite(store, graph, head, index, "reader", missing))
        require(store.read("HEAD#" + cap.SCOPE) is None)
        return dict(report, schema="qualified/v1", independent_parser=True,
                    tile_probes=len(TILES), tile_top3=dict(tiles), probes=len(ATLAS),
                    top3={k: sum(r) for k, r in ranks.items()},
                    reopened=reads, abstained=3, source_sha256=index["sources"][cap.DOCUMENT]["sha256"])


def main():
    parser = argparse.ArgumentParser(prog="python -m tools.etl.hybrid", description=__doc__, allow_abbrev=False)
    parser.add_argument("--standalone", action="store_true", help="use verified local Linux archive")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--visual", action="store_true", help="include offline CLIP page ranking")
    mode.add_argument("--atlas", action="store_true", help="run only the 190-page downstream gate")
    mode.add_argument("--qualified", action="store_true", help="exercise the normalized import boundary")
    mode.add_argument("--mixed", action="store_true", help="compare raw lanes across an edition switch")
    parser.add_argument("--graph-vote", action="store_true", help="measure additional bench graph votes")
    args = parser.parse_args()
    if args.graph_vote and (args.atlas or args.qualified or args.mixed):
        parser.error("--graph-vote requires the small bench")
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    try:
        # Both local launchers import the driver, which may load PyArrow.
        embeddings.initialize()
        launcher = connection.local_graph
        if args.standalone:
            from .standalone import sandbox
            launcher = sandbox
        with launcher() as graph:
            if args.qualified:
                from .sample import exercise
                report = exercise(graph)
            elif args.mixed:
                from .mixed import exercise
                report = exercise(graph)
            else:
                report = _large(graph) if args.atlas else _small(graph, args.visual, args.graph_vote)
        print(core.canonical(report).decode())
    except Exception:
        print('{"status":"blocked"}')
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
