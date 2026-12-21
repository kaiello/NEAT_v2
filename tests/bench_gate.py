"""R19. Paired ranking on one active ticket. Truth is never passed into search."""
from base64 import b64decode
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from neat import bench, core
from neat.extract import extract
from neat.local_client import ask, open_source
from .bench_cases import DEV, HOLDOUT, REDIRECT, TRUTH


PINS = {
    "r1": {"guide": "a666dcf241500840f91ebcae8f348bc1c6523fb0f26dd2d71760fc8273ce4ff0",
           "atlas": "5c964b6adeccddf241ed2fa5b9aaaaf177f57c76e610206179191e5e90d1c072"},
    "r2": {"guide": "64d3c37a1f35bd2698c9556ed9bd421c95e64059aace3f84675551fd077f5366",
           "atlas": "c2f1df7296bcb3fd2c5791caeda6c1859d11793cbeb3c1ffa72a5209d7de7552"},
}


def check(condition, case):
    if not condition:
        raise RuntimeError("bundle gate failed at " + case)


def route(seed):
    return [("DIRECT", seed)] + ([REDIRECT[seed]] if seed in REDIRECT else [])


def reopen(rt, got, index, originals, decoded, case):
    """Walk the expected edges independently. Check the GET even for a wrong hit."""
    check(got["scope"] == "bench" and got["edition"] == "r1" and got["generation"] == 1
          and got["build"] == index["build"] and got["view"] == "original_page_only", case)
    assets = {a["key"]: a for a in index["assets"]}
    hits = got.get("hits") or [{"seed": got["candidates"][0], "path": got["path"]}]
    check([h["seed"] for h in hits] == got["candidates"], case)
    if got["status"] != "verified":
        check((got["status"] == "sources") == all(h["basis"] == "reference" for h in hits), case)
        for hit in hits:
            check(hit["basis"] in ("reference", "lexical", "hybrid", "semantic"), case)
            check(hit["relevance"] == ("lookup" if hit["basis"] == "reference" else "related"), case)
    wanted = {}
    for hit in hits:
        for step, (via, key) in zip(hit["path"], route(hit["seed"]), strict=True):
            a = assets[key]
            check(step == dict(id=a["id"], via=via, evidence=[p["id"] for p in a["parts"]]), case)
            for p, truth in zip(a["parts"], TRUTH[key], strict=True):
                check(tuple(p[k] for k in ("document", "page", "label", "line", "quote")) == truth, case)
                wanted[p["id"]] = dict(p, asset=key, kind=a["kind"])
    check([row["id"] for row in got["evidence"]] == list(wanted), case)
    check(got["sources"].keys() == {p["document"] for p in wanted.values()}, case)
    for item in got["evidence"]:
        row = dict(item)
        link = row.pop("link")
        check(row == wanted[row["id"]], case)
        doc, page = row["document"], row["page"]
        url = urlsplit(link)
        pins = {k: [str(got[k])] for k in ("edition", "generation", "build")}
        check(url.path == "/pilot/v1/source/" + row["id"] and url.fragment == f"page={page}"
              and parse_qs(url.query) == dict(pins, document=[doc], page=[str(page)]), case)
        response = open_source(rt, link)
        raw = b64decode(response["body"], validate=True)
        check(response["statusCode"] == 200 and raw == originals[doc]
              and got["sources"][doc] == dict(version=index["sources"][doc]["version"],
                                               sha256=sha256(raw).hexdigest()), case)
        # Re-extract once per distinct pinned PDF from actual GET bytes. Every
        # subsequent response must match the same frozen bytes in full.
        if doc not in decoded:
            decoded[doc] = extract(raw)
        sheet = decoded[doc][page - 1]
        text = "\n".join(sheet["lines"])
        check(row["index"] == page - 1 and sheet["lines"][0] == "Page " + row["label"]
              and sheet["method"] == row["method"] == ("ocr" if row["asset"] == "status flag" else "native")
              and sha256(text.encode()).hexdigest() == row["text_sha256"]
              and sheet["lines"][row["line"] - 1] == text[row["start"]:row["end"]] == row["quote"], case)


def score(rt, rows, index, raw, decoded):
    stats = dict(support=0, complete=0, strict=0, misses=[], extra={}, extra_links=0, links=0,
                 negatives=0, abstained=0, ambiguous=0, clarified=0, unresolved=[], partial=0)
    for n, (question, mode, expected) in enumerate(rows, 1):
        case = str(n)
        got = ask(rt, question)
        status = got["status"]
        found = got.get("candidates", [])
        check(len(set(found)) == len(found) <= 3, case)
        if "evidence" in got:
            check(status in ("verified", "sources", "candidates") and found, case)
            reopen(rt, got, index, raw, decoded, case)
            stats["links"] += len(got["evidence"])
            required = set(expected) if mode == "support" else set()
            relevant = {name for seed in required for _, name in route(seed)}
            stats["extra_links"] += sum(p["asset"] not in relevant for p in got["evidence"])
            extra = set(found) - required
            if extra:
                stats["extra"][case] = sorted(extra)
            if status == "verified":
                check(found == expected and mode == "support", case)
        else:
            check(got == {"status": "abstained"} or (status == "ambiguous"
                  and got == dict(status=status, candidates=found) and len(found) >= 2), case)
            found = []
        if mode == "support":
            stats["support"] += 1
            if set(expected) <= set(found):
                stats["complete"] += 1
                stats["strict"] += int(set(expected) == set(found))
            else:
                stats["partial"] += int(bool(set(expected) & set(found)))
                stats["misses"].append(n)
        elif mode == "abstain":
            stats["negatives"] += 1
            stats["abstained"] += int(status == "abstained")
        else:
            stats["ambiguous"] += 1
            if status == "ambiguous" and got["candidates"] == expected:
                stats["clarified"] += 1
            else:
                stats["unresolved"].append(n)
    return stats


def evaluate(rt, ranker):
    check(sha256(Path(__file__).with_name("bench_cases.py").read_bytes()).hexdigest() ==
          "9ba1664f33dc1438635e028fab9253dd99d74c655afcd8d16b7d43617405708e", "matrix")
    for edition, pins in PINS.items():
        check({d: sha256(data[0]).hexdigest() for d, data in bench.sample(edition).items()}
              == pins, "frozen originals")
    head = rt.store.read("HEAD#" + rt.scope)
    index, raw = core.load(rt.store, rt.scope, head["build"])
    check({d: sha256(data).hexdigest() for d, data in raw.items()} == PINS["r1"], "readback")

    # Test process only. No permissions, graph work, handler responses or GETs
    # are cached. The selector sees no labels from the question matrix.
    @lru_cache(maxsize=128)
    def paired(question, quotes):
        return tuple(ranker(question, list(quotes)))

    def e5(question, quotes):
        return paired(question, tuple(quotes))

    variants = {"v1_lexical": replace(rt, previous=True),
                "v1_e5": replace(rt, previous=True, ranker=e5),
                "lexical": rt, "e5_no_redirects": replace(rt, ranker=e5, follow=False),
                "e5": replace(rt, ranker=e5)}
    decoded = {}
    results = {split: {name: score(worker, rows, index, raw, decoded)
                       for name, worker in variants.items()}
               for split, rows in (("dev", DEV), ("holdout", HOLDOUT))}
    return dict(k=3, splits=results, e5_batches=paired.cache_info().misses)
