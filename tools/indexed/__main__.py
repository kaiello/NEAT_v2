"""Ask a local synthetic reader and optionally reopen its original citations."""
import argparse
from base64 import b64decode
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
import logging
from tempfile import TemporaryDirectory

from neat import connection, core, handlers
from neat.core import require
from neat.local_client import ask, open_source
from tools.etl import embeddings, pipeline, release
from tools.etl.__main__ import _ingest
from tools.etl.hybrid import bench
from . import sample
from .reader import Bundle, Reader


def launcher(standalone: bool):
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    embeddings.initialize()  # Before graph driver or parser dependencies.
    if standalone:
        from tools.etl.hybrid.standalone import sandbox
        return sandbox()
    return connection.local_graph()


def bundle(graph, folder: str) -> handlers.Runtime:
    rt = release.runtime(pipeline.Objects(folder), graph)
    sealed = _ingest(rt.store, "first", "r1", 0, 2, True)
    release.publish(rt, "first", sealed["sha256"], 0)  # Disposable fixture only.
    engine = bench.stage(rt, "first")
    engine.build()
    return replace(rt, indexed=Reader(Bundle(engine, rt)))


def qualified(graph) -> tuple[handlers.Runtime, bytes]:
    adapter, pdf = sample.build(graph)
    rt = handlers.Runtime(None, adapter.engine.head["scope"], graph, "local", "local",
                          indexed=Reader(adapter))
    return rt, pdf


@contextmanager
def session(standalone: bool, book: bool):
    with launcher(standalone) as graph, TemporaryDirectory() as folder:
        yield qualified(graph)[0] if book else bundle(graph, folder)


def _reopen(rt, link: str) -> dict:
    response = open_source(rt, link)
    require(response["statusCode"] == 200)
    data = b64decode(response["body"], validate=True)
    return dict(link=link, bytes=len(data), sha256=sha256(data).hexdigest())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--standalone", action="store_true", help="use verified local Linux archive")
    parser.add_argument("--qualified", action="store_true", help="use the synthetic normalized book")
    parser.add_argument("--question", required=True, action="append", help="one English lookup, repeatable")
    parser.add_argument("--reopen", action="store_true", help="fetch cited PDFs through Source in this session")
    args = parser.parse_args(argv)
    with session(args.standalone, args.qualified) as rt:
        for text in args.question:
            result = ask(rt, text)
            report = dict(result=result)
            if args.reopen:
                report["reopened"] = [_reopen(rt, row["link"]) for row in result.get("evidence", [])]
            print(core.canonical(report).decode())
            if result["status"] in ("invalid", "withheld", "unavailable"):
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
