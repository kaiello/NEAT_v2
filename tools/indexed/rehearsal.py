"""R70/R71. Fixed public examples only. Never accept a runtime, pack or path."""
import sys

from neat import core, handlers
from neat.core import require
from . import __main__ as cli, cases, check, integration
from .grading import Release


def _head(rt: handlers.Runtime, pin: Release) -> dict:
    readers = ["reader", "limited"] if pin.qualified else ["limited", "reader"]
    head = dict(scope=pin.scope, edition=pin.edition, build=pin.build, generation=pin.generation,
                access=dict(read=readers, source=["reader"]))
    head["ticket"] = core.identify("ticket", head)
    require(core.canonical(rt.indexed.current("reader")) == core.canonical(head))
    return head


def check_owners(entries: dict) -> int:
    pin = cases.BUNDLE
    require(set(entries) == {owner.evidence for owner in pin.owners.values()})
    for line, owner in pin.owners.items():
        row = entries[owner.evidence]
        expected = dict(line._asdict(), role=owner.part_role, header=owner.header, origin=owner.origin,
                        occurrence=pin.occurrences.get(line), region=None)
        expected["key"] = expected.pop("asset")
        require(core.canonical({k: row[k] for k in expected}) == core.canonical(expected))
    return len({row["occurrence"] for row in entries.values()} - {None})


def validate() -> dict:
    with cli.session(True, False) as rt:
        head = _head(rt, cases.BUNDLE)
        view = rt.indexed.adapter.snapshot("reader")["registry"]
        native = rt.indexed.adapter.engine.verify()
        docs = view.bundle["documents"]
        require({doc: (v["source"]["version"], v["source"]["sha256"]) for doc, v in docs.items()}
                == cases.BUNDLE.sources)
        require({doc: v["pages"] for doc, v in docs.items()} == dict(guide=3, atlas=5, plates=2))
        require(native == dict(assets=13, pages=10, passages=17, visuals=0, online=["fulltext", "vector"]))
        require(sorted((e["source"], e["target"], e["relation"]) for e in view.edges)
                == sorted((a.asset, b.asset, "redirect") for a, b in
                          (cases.LAMP, cases.LATCH[:2])))
        occurrences = check_owners(view.entries)
        require(occurrences == 7 and head == view.head == rt.indexed.current("reader"))
        # Only the disposable fixture may change grants. Compare all fields
        # before emitting numeric counters from the existing lifecycle check.
        reads = integration.run(rt)
        require(reads == dict(owners=17, supported=6, reopened=16, ranges=16, altered=7, rotations=2))
        return dict(reads, originals=len(docs), physical_pages=sum(v["pages"] for v in docs.values()),
                    assets=native["assets"], indexed_pages=native["pages"], vectors=native["passages"],
                    online=len(native["online"]), edges=len(view.edges), occurrences=occurrences)


def aggregate(stats: dict) -> dict:
    """Release only the reviewed aggregate fields, never the grader's case indices."""
    expected = dict(total=17, matched=17, disposition=17, routes=17, seeds=17, ordered=17, typed=17,
                    support=7, correct_support=7, ambiguous=1, correct_ambiguous=1, abstain=9,
                    correct_abstain=9, related=0, missing=0, surplus=0, missing_links=0,
                    context=0, reopened=10)
    require(stats["misses"] == [])
    require(all(type(stats[k]) is int and stats[k] == v for k, v in expected.items()))
    return {k: stats[k] for k in expected}


def evaluate() -> dict:
    with cli.launcher(True) as graph:
        rt, pdf = cli.qualified(graph)
        head = _head(rt, cases.BOOK)
        stats, _ = check.measure(rt, cases.QUALIFIED + cases.BOOK_REVIEW, head, {"book": pdf})
        require(head == rt.indexed.current("reader"))
        return aggregate(stats)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    jobs = {"validate-corpus": validate, "blind-eval": evaluate}
    if len(args) != 1 or args[0] not in jobs:
        print(core.canonical(dict(synthetic=True, status="invalid")).decode())
        return 2
    try:
        counts = jobs[args[0]]()
        report = core.canonical(dict(synthetic=True, skill=args[0], status="passed", counts=counts))
    except Exception:
        print(core.canonical(dict(synthetic=True, status="failed")).decode())
        return 1
    print(report.decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
