"""R71. Public end-to-end checks via the ordinary Search and Source handlers."""
import argparse
from base64 import b64decode
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.parse import parse_qs, urlsplit

from neat import core, handlers, rank
from neat.core import require
from neat.local_client import ask, open_source
from tools.etl import pipeline

from . import __main__ as cli
from .cases import BENCH, DOCUMENTS, QUALIFIED
from .grading import grade


def check_identity(build: str, row: dict, qualified: bool) -> None:
    """Bind the issued link to the exact printed segment, even on a shared page."""
    aid = core.identify("asset", build, row["document"], row["asset"], row["kind"])
    require(row.get("asset_id", aid) == aid)
    anchor = {k: row[k] for k in ("page", "label", "line", "method", "quote")}
    if qualified:
        anchor["occurrence"] = row["occurrence"]
        expected = core.identify("qualified-segment", aid, anchor)
    else:
        anchor.update({k: row[k] for k in ("index", "start", "end", "text_sha256", "document")})
        expected = core.identify("evidence", aid, anchor)
    require(row["id"] == expected)


def _read(rt, head, raw, got, row):
    doc, page = row["document"], row["page"]
    check_identity(head["build"], row, doc == "book")
    pdf = raw[doc]
    digest = sha256(pdf).hexdigest()
    version = "v1" if doc == "book" else digest
    require(got["sources"][doc] == dict(sha256=digest, version=version))
    require(row["index"] == page - 1 and core.matches(core.ID, row["id"]))
    url = urlsplit(row["link"])
    require(url.path == "/pilot/v1/source/" + row["id"] and url.fragment == f"page={page}")
    require(parse_qs(url.query, keep_blank_values=True) == dict(
        edition=["r1"], generation=["1"], build=[head["build"]], page=[str(page)], document=[doc]))
    for span, status, expected in ((None, 200, pdf), ("bytes=5-23", 206, pdf[5:24])):
        result = open_source(rt, row["link"], span)
        require(result["statusCode"] == status and b64decode(result["body"], validate=True) == expected)
        if span:
            require(result["headers"]["Content-Range"] == f"bytes 5-23/{len(pdf)}")


def _typed(got, occurrences):
    paths = [got["path"]] if "path" in got else [h["path"] for h in got["hits"]]
    for key, path in zip(got["candidates"], paths, strict=True):
        roles = {"purge lamp": ["DIRECT", "SEE_ALSO"], "detent": ["DIRECT", "REDIRECT"],
                 "latch service": ["DIRECT", "REFERENCES"]}
        require([p["via"] for p in path] == roles.get(key, ["DIRECT"]))
    for row in got["evidence"]:
        # The original inventory recognizes figure/table captions only.
        # The bench image has a typed passage ID and no geometric occurrence.
        if row["kind"] == "image":
            require(row["asset"] == "I8" and row["occurrence"] is None)
        if row["kind"] == "figure" or row["quote"].startswith("Table "):
            occ = row["occurrence"]
            require(core.matches(core.ID, occ))
            loc = row["document"], row["page"], row["line"], row["asset"]
            require(occurrences.setdefault(occ, loc) == loc)
        if row["asset"] == "T7" and row["line"] > 2:
            require(row["cells"] == {3: ["Lens caps", "2"], 4: ["Foam pads", "3"]}[row["line"]])


def measure(rt, cases, head, originals):
    times, misses, links, counts, occurrences = [], [], set(), Counter(), {}
    for i, case in enumerate(cases, 1):
        start = perf_counter()
        got = ask(rt, case.question, edition="r1", generation=1)
        times.append((perf_counter() - start) * 1000)
        score = grade(case, got, indexed=rt.indexed is not None)
        counts["disposition"] += int(score["disposition"] == case.mode)
        for k in ("seeds", "routes", "ordered", "typed"):
            counts[k] += int(score[k])
        counts.update({case.mode: 1, "correct_" + case.mode: int(score["matched"]),
                       "related": int(score["disposition"] == "related"),
                       "surplus": score["surplus"], "missing": score["missing"],
                       "context": score["context"], "matched": int(score["matched"])})
        if not score["matched"]:
            misses.append(i)
        if got.get("evidence"):
            require(all(got[k] == head[k] for k in ("scope", "edition", "build", "generation")))
            if rt.indexed:
                _typed(got, occurrences)
            for row in got["evidence"]:
                _read(rt, head, originals, got, row)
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
    reports["indexed"], links = measure(rt, BENCH, head, originals)
    reports["documents"], extra = measure(rt, DOCUMENTS, head, originals)
    links |= extra
    _denials(rt, links)
    handlers.index(dict(build=head["build"], expected=1, access=dict(read=[], source=[])), None, runtime=rt)
    require(ask(rt, "T7") == dict(status="withheld"))
    for link in links:
        for span in (None, "bytes=0-7"):
            require(open_source(rt, link, span)["statusCode"] == 404)
    reports["revoked_links"] = len(links)

    book, pdf = cli.qualified(graph)
    require(sha256(pdf).hexdigest() == "94d24f46f9b65ae8aa5b221be6012f83ca4b09ba41794ffcf212d5a3f23a2869")
    reports["qualified"], links = measure(book, QUALIFIED, book.indexed.current("reader"), {"book": pdf})
    _denials(book, links)
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", action="store_true")
    with cli.launcher(parser.parse_args().standalone) as graph, TemporaryDirectory() as folder:
        reports = run(graph, folder)
    print(core.canonical(reports).decode())
    return int(any(reports[k]["misses"] for k in ("indexed", "documents", "qualified")))


if __name__ == "__main__":
    raise SystemExit(main())
