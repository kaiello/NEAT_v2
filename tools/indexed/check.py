"""R71. Public end-to-end checks via the ordinary Search and Source handlers."""
import argparse
from base64 import b64decode
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from neat import core, handlers, rank
from neat.core import require
from neat.local_client import ask, open_source
from tools.etl import pipeline

from . import __main__ as cli
from .cases import BENCH, BOOK_REVIEW, DOCUMENTS, GUARDS, QUALIFIED, REVIEW
from .grading import check_identity, grade


def _read(rt, rev, raw, row):
    doc = row["document"]
    check_identity(rev.build, row, rev.qualified)
    pdf = raw[doc]
    require(sha256(pdf).hexdigest() == rev.sources[doc][1])
    for span, status, expected in ((None, 200, pdf), ("bytes=5-23", 206, pdf[5:24])):
        result = open_source(rt, row["link"], span)
        require(result["statusCode"] == status and b64decode(result["body"], validate=True) == expected)
        if span:
            require(result["headers"]["Content-Range"] == f"bytes 5-23/{len(pdf)}")


def measure(rt, cases, head, originals):
    times, misses, links, counts = [], [], set(), Counter()
    for i, case in enumerate(cases, 1):
        start = perf_counter()
        rev = case.release
        got = ask(rt, case.question, edition=rev.edition, generation=rev.generation)
        times.append((perf_counter() - start) * 1000)
        score = grade(case, got, indexed=rt.indexed is not None)
        counts["disposition"] += int(score["exact"])
        for k in ("seeds", "routes", "ordered", "typed"):
            counts[k] += int(score[k])
        counts.update({case.mode: 1, "correct_" + case.mode: int(score["matched"]),
                       "related": int(score["disposition"] == "related"),
                       "surplus": score["surplus"], "missing": score["missing"],
                       "missing_links": score["missing_links"],
                       "context": score["context"], "matched": int(score["matched"])})
        if not score["matched"]:
            misses.append(i)
        if got.get("evidence"):
            require(all(got[k] == head[k] for k in ("scope", "edition", "build", "generation")))
            for row in got["evidence"]:
                if not row.get("link"):
                    continue
                _read(rt, rev, originals, row)
                links.add(row["link"])
                counts["reopened"] += 1
    stats = dict(counts, total=len(cases), misses=misses, median_search_ms=round(median(times), 2))
    return stats, links


def _denials(rt, links):
    for args in (dict(who="limited"), dict(who="absent"), dict(edition="r2"), dict(generation=2)):
        require(ask(rt, "A2", **args) == dict(status="withheld"))
    for link in links:
        wrong = link.replace("generation=1", "generation=2")
        for url, who in ((link, "limited"), (wrong, "reader")):
            for span in (None, "bytes=0-7"):
                require(open_source(rt, url, span, who)["statusCode"] == 404)


def run(graph, folder):
    rt = cli.bundle(graph, folder)
    head = rt.indexed.current("reader")
    originals = {k: v[0] for k, v in pipeline._fixture("r1").items()}
    reports = {}
    for selector in ("v3", "evidence_first"):
        default = replace(rt, indexed=None, selector=selector)
        reports[selector], _ = measure(default, BENCH, head, originals)
    e5 = replace(rt, indexed=None, selector="v3", ranker=rank.scorer())
    reports["v3_e5"], _ = measure(e5, BENCH, head, originals)
    reports["v3_review"], _ = measure(replace(rt, indexed=None, selector="v3"), REVIEW, head, originals)
    reports["indexed"], links = measure(rt, BENCH, head, originals)
    reports["documents"], extra = measure(rt, DOCUMENTS, head, originals)
    links |= extra
    reports["review"], extra = measure(rt, REVIEW, head, originals)
    links |= extra
    reports["guards"], extra = measure(rt, GUARDS, head, originals)
    links |= extra
    _denials(rt, links)
    handlers.index(dict(build=head["build"], expected=1, access=dict(read=[], source=[])), None, runtime=rt)
    require(ask(rt, "T7") == dict(status="withheld"))
    for link in links:
        for span in (None, "bytes=0-7"):
            require(open_source(rt, link, span)["statusCode"] == 404)
    reports["revoked_links"] = len(links)

    book, pdf = cli.qualified(graph)
    reports["qualified"], links = measure(book, QUALIFIED, book.indexed.current("reader"), {"book": pdf})
    reports["book_review"], extra = measure(book, BOOK_REVIEW, book.indexed.current("reader"), {"book": pdf})
    _denials(book, links | extra)
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", action="store_true")
    with cli.launcher(parser.parse_args().standalone) as graph, TemporaryDirectory() as folder:
        reports = run(graph, folder)
    print(core.canonical(reports).decode())
    groups = ("indexed", "documents", "qualified", "review", "book_review", "guards")
    # The guard pairs require the correctly labelled opener for each late match.
    return int(any(reports[k]["misses"] for k in groups)
               or reports["guards"]["context"] != sum(len(case.context) for case in GUARDS))


if __name__ == "__main__":
    raise SystemExit(main())
