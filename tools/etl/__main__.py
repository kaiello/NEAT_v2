"""Private synthetic rehearsal. No arbitrary inputs, network clients or live targets."""
import argparse
from contextlib import nullcontext, suppress
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from neat import connection, core, handlers
from neat.core import require
from neat.local_client import ask, open_source
from . import embeddings, pipeline as etl, release


FOLDER = Path("out/parallel-ingest")


class _Blocked(ValueError):
    """Only explicit operator-facing reason codes may reach the report."""

    def __init__(self, reason: str):
        self.reason = reason


def _ingest(store, run, edition, expected, workers, e5, plan_only=False, pool=None):
    start = perf_counter()
    require(core.matches(core.SLUG, run) and type(expected) is int and type(e5) is bool)
    if store.read("SEAL#" + run) is not None:
        # Resolve request mismatches from the saved plan before opening originals.
        state = store.read("PLAN#" + run)
        require(state)
        pin = state["ref"]
        info = etl._open(store, pin)
        require(info["run"] == run)
        if (edition, expected, e5) != (info["edition"], info["expected"], info["e5"] is not None):
            raise _Blocked("plan_mismatch")
        count = len(info["pages"])
        ready = done = perf_counter()
        # Verify all versions even for a plan-only retry.
        seal, root = etl._build(store, run, None)
        refs = root["shards"]
    else:
        pin = etl.plan(store, run, edition, expected, e5)
        count = len(etl.tasks(store, pin))
        ready = perf_counter()
        if not plan_only:
            refs = etl.work(store, run, workers, reuse=pool)
            done = perf_counter()
            seal = etl.assemble(store, run, refs)
    if plan_only:
        return dict(plan=pin["sha256"], pages=count, tasks=count * (3 if e5 else 2))
    stop = perf_counter()
    return dict(sha256=seal["sha256"], workers=workers, pages=count, shards=len(refs),
                seconds=round(stop-start, 4), work_s=round(done-ready, 4), join_s=round(stop-done, 4),
                pages_per_s=round(count/(stop-start), 3))


def benchmark(e5: bool) -> dict:
    results, baseline = [], None
    # Keep shared import and fixture initialization out of the first timing.
    if e5:
        embeddings.runtime()
    etl._fixture("r1")
    for workers in (1, 2, 4):
        with etl.processes(workers) as pool:
            for trial in range(4):
                with TemporaryDirectory() as folder:
                    store = etl.Objects(folder)
                    row = _ingest(store, "trial", "r1", 0, workers, e5, pool=pool)
                    raw = store.get(etl.sealed(store, "trial"))
                    require(baseline is None or baseline == raw)
                    baseline = raw
                    results.append(dict(row, trial=trial))
    return dict(e5=e5, identical=True, results=results)


def smoke(e5: bool, neo4j: bool) -> dict:
    if e5:
        embeddings.initialize()
    with TemporaryDirectory() as folder:
        store = etl.Objects(folder)
        first = _ingest(store, "first", "r1", 0, 2, e5)
        second = _ingest(store, "second", "r2", 1, 2, e5)
        with connection.local_graph() if neo4j else nullcontext() as graph:
            rt = release.runtime(store, graph)
            reopened = 0
            for g, (run, row) in enumerate((("first", first), ("second", second), ("first", first))):
                release.publish(rt, run, row["sha256"], g, rollback=g == 2)
                counts = release.review(rt, run, active=True)
                reopened += counts["reopened"]
                result = ask(rt, "latch service")
                require([p["page"] for p in result["evidence"]] == ([1, 2, 3] if g == 1 else [1, 1, 2]))
                if g == 0:
                    old = result["evidence"][-1]["link"]
                else:
                    require(open_source(rt, old)["statusCode"] == 404)
            live = result["evidence"][-1]["link"]
            require(open_source(rt, live, who="limited")["statusCode"] == 404)
            handlers.index(dict(build=counts["build"], expected=3, access=dict(read=[], source=[])),
                           None, runtime=rt)
            require(open_source(rt, live)["statusCode"] == 404 and ask(rt, "Q4")["status"] == "withheld")
            return dict(graph="neo4j" if neo4j else "double", e5=e5, reopened=reopened,
                        ranges=reopened, rollback=True, revoked=True, sha256=[first["sha256"], second["sha256"]])


def _run(args):
    if args.cmd == "benchmark":
        return benchmark(args.e5)
    if args.cmd == "smoke":
        return smoke(args.e5, args.neo4j)
    require(not FOLDER.parent.is_symlink() and not FOLDER.is_symlink()
            and not (FOLDER / "neat.sqlite3").is_symlink())
    if args.cmd == "ingest":
        store = etl.Objects.existing(FOLDER) if (FOLDER / "neat.sqlite3").exists() else etl.Objects(FOLDER)
        head = store.read("HEAD#" + etl.SCOPE)
        if args.expected != (head["generation"] if head else 0):
            raise _Blocked("stale_generation")
        return _ingest(store, args.run, args.edition, args.expected, args.workers, args.e5, args.plan_only)
    rt = release.runtime(etl.Objects.existing(FOLDER))
    if args.cmd == "review":
        return release.review(rt, args.run, args.active)
    return release.publish(rt, args.run, args.approved, args.expected, args.rollback)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="cmd", required=True)
    for name in ("ingest", "review", "publish", "benchmark", "smoke"):
        sub = commands.add_parser(name, allow_abbrev=False)
        if name in ("ingest", "review", "publish"):
            sub.add_argument("--run", required=True)
        if name in ("ingest", "publish"):
            sub.add_argument("--expected", type=int, required=True)
        if name in ("ingest", "benchmark", "smoke"):
            sub.add_argument("--e5", action="store_true")
        if name == "ingest":
            sub.add_argument("--edition", choices=("r1", "r2"), required=True)
            sub.add_argument("--workers", type=int, choices=(1, 2, 4), default=2)
            sub.add_argument("--plan-only", action="store_true")
        if name == "review":
            sub.add_argument("--active", action="store_true")
        if name == "publish":
            sub.add_argument("--approved", required=True)
            sub.add_argument("--rollback", action="store_true")
        if name == "smoke":
            sub.add_argument("--neo4j", action="store_true")
    args = parser.parse_args()
    try:
        result = _run(args)
    except Exception as error:
        failure = dict(status="blocked", command=args.cmd)
        if isinstance(error, _Blocked):
            failure["reason"] = error.reason
        # Never reopen a source for diagnostics after an active review was refused.
        elif args.cmd == "ingest" or (args.cmd == "review" and not args.active):
            with suppress(Exception):
                store = etl.Objects.existing(FOLDER)
                if store.read("SEAL#" + args.run) is None:
                    failure.update(etl.incomplete(store, args.run))
                elif isinstance(error, (ValueError, KeyError, TypeError)):
                    # Confirm stored versions without repeating OCR or model inference.
                    try:
                        etl._build(store, args.run, None)
                    except (ValueError, KeyError, TypeError):
                        failure["reason"] = "missing_or_inconsistent_artifact"
        print(core.canonical(failure).decode())
        return 1
    print(core.canonical(result).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
