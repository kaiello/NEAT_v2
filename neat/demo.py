"""Exercise the actual handlers with fictional material and a fresh native graph."""
import argparse
from base64 import b64decode
from dataclasses import replace
from hashlib import sha256
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import handlers
from .connection import local_graph
from .fixtures import stage
from .local_client import ask, open_source
from .store import LocalStore


def check(condition):
    if not condition:
        raise RuntimeError("synthetic acceptance failed")


def build(rt, edition):
    if rt.scope == "valve":
        from . import valve
        ref = valve.stage(rt.store, edition, rt.scope)
    elif rt.scope == "relay":
        from . import relay
        ref = relay.stage(rt.store, edition, rt.scope)
    elif rt.scope == "bench":
        from . import bench
        ref = bench.stage(rt.store, edition, rt.scope)
    else:
        ref = stage(rt.store, edition)
    result = handlers.ingest({"manifest": ref}, None, runtime=rt)
    check(result == handlers.ingest({"manifest": ref}, None, runtime=rt))
    return result["build"]


def promote(rt, ident, expected, **policy):
    return handlers.index(dict(build=ident, expected=expected, **policy), None, runtime=rt)


def inspect(rt, result):
    links = []
    for part in result["evidence"]:
        link = part["link"]
        check(link.endswith("#page=" + str(part["page"])))
        response = open_source(rt, link)
        check(response["statusCode"] == 200)
        raw = b64decode(response["body"], validate=True)
        pin = result["sources"][part["document"]] if "document" in part else result["source"]
        check(sha256(raw).hexdigest() == pin["sha256"])
        check(part["index"] + 1 == part["page"])
        links.append(link)
    return links


def smoke(rt, first):
    cases = {}
    for term, via in [("What is pull angle?", "SEE_ALSO"), ("toe temper", "REFERENCES")]:
        result = ask(rt, term)
        check([p["via"] for p in result["path"]] == ["DIRECT", via])
        check(ask(replace(rt, follow=False), term) == {"status": "abstained"})
        cases[via] = len(inspect(rt, result))
    for term in ("B16A", "B16B", "B16C", "T4", "I4", "marker"):
        result = ask(rt, term)
        check(result["candidates"] == [term])
        cases[term] = len(inspect(rt, result))
    check(result["evidence"][0]["method"] == "ocr")
    check(ask(rt, "B16") == {"status": "ambiguous", "candidates": ["B16A", "B16B", "B16C"]})
    for term in ("B16D", "Explain B23(J)", "Table B16A"):
        check(ask(rt, term) == {"status": "abstained"})
    check(ask(rt, "B23(J)", "other") == {"status": "withheld"})
    check(ask(rt, "B23(J)", edition="r2") == {"status": "withheld"})
    second = build(rt, "r2")
    history = []
    previous = None
    for i, ident in enumerate([first, second, first]):
        if i:
            promote(rt, ident, i)
            check(open_source(rt, previous)["statusCode"] == 404)
        result = ask(rt, "Show B23(J)")
        previous = inspect(rt, result)[0]
        pages = [p["page"] for p in result["evidence"]]
        labels = [p["label"] for p in result["evidence"]]
        check(pages == ([4, 5] if i == 1 else [3, 4]) and labels == ["B-1", "B-2"])
        check(result["build"] == ident and result["generation"] == i + 1)
        check(open_source(rt, previous, "bytes=0-4")["statusCode"] == 206)
        check(open_source(rt, previous, "bytes=0-4", "limited")["statusCode"] == 404)
        history.append(dict(generation=i+1, edition=result["edition"], pages=pages, labels=labels))
    return dict(status="passed", verified=cases, graph_off_abstained=2,
                stale_links_withheld=2, history=history)


@lru_cache(maxsize=1)
def _semantic():
    from .rank import scorer
    return scorer(Path("out/models"))


def semantic_rank(question, documents):
    return _semantic()(question, documents)


def compare(rt):
    rt = replace(rt, expand=False)
    semantic = replace(rt, ranker=semantic_rank)
    # Fixed experiments. Measure retrieval only, never claim a verified answer here.
    results = []
    for question, key in [("green tray", "marker"), ("paper wing", "B16A"),
                          ("blue pen in a green container", "marker"),
                          ("inventory of marionettes", "T4")]:
        row = {"expected": key}
        for lane, runtime in [("lexical", rt), ("e5", semantic)]:
            got = ask(runtime, question)
            check(got["status"] in ("candidates", "abstained"))
            row[lane] = got.get("candidates", [])
        results.append(row)
    return {"k": 3, "probes": results}


def live(rt):
    from .router import route
    calls = []

    def suggest(text):
        check(not calls)
        response = route(text, live=True)
        calls.append(response)
        return response

    result = ask(replace(rt, proposal=suggest), "What is pull angle?")
    check(len(calls) == 1 and [p["via"] for p in result["path"]] == ["DIRECT", "SEE_ALSO"])
    safe = {k: v for k, v in calls[0].items() if k in {"date", "model", "status", "intent", "reason"}}
    return {"provider": "DeepSeek", "router": safe, "local_result": result["status"],
            "reopened": inspect(rt, result)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    query = commands.add_parser("query")
    query.add_argument("question")
    query.add_argument("--corpus", choices=["stage", "bench", "relay", "valve"], default="stage")
    commands.add_parser("bench-eval", help="paired guide and atlas retrieval with pinned E5")
    commands.add_parser("relay-eval", help="paired retrieval on the three Relay originals")
    commands.add_parser("valve-eval", help="paired retrieval on the four Valve originals")
    query.add_argument("--semantic", action="store_true", help="add pinned local E5 candidates")
    query.add_argument("--edition", help="expected active edition, never selects a different one")
    query.add_argument("--generation", type=int)
    commands.add_parser("evaluate").add_argument("split", choices=["dev", "holdout"])
    commands.add_parser("smoke")
    commands.add_parser("compare")
    commands.add_parser("live-route", help="one separately approved synthetic API request")
    args = parser.parse_args()
    bundles = {"bench-eval": "bench", "relay-eval": "relay", "valve-eval": "valve"}
    if args.action in bundles or args.action in ("evaluate", "compare") or getattr(args, "semantic", False):
        _semantic()  # Initialize before Docling on Windows. No question or evidence scored here.
    with TemporaryDirectory() as root, local_graph() as graph:
        scope = bundles.get(args.action, getattr(args, "corpus", "stage"))
        rt = handlers.Runtime(LocalStore(root), scope, graph, "local", "local")
        first = build(rt, "r1")
        promote(rt, first, 0, access={"read": ["reader", "limited"], "source": ["reader"]})
        if args.action == "query":
            pins = {k: v for k, v in vars(args).items()
                    if k in ("edition", "generation") and v is not None}
            if args.semantic:
                rt = replace(rt, ranker=semantic_rank)
            report = ask(rt, args.question, **pins)
            if "evidence" in report:
                inspect(rt, report)
        elif args.action == "evaluate" or args.action in bundles:
            from tests.relay_gate import evaluate
            report = evaluate(rt, semantic_rank, split=getattr(args, "split", None))
        elif args.action == "smoke":
            report = smoke(rt, first)
        elif args.action == "compare":
            report = compare(rt)
        else:
            report = live(rt)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
