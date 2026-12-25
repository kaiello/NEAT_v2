"""Score only the independently authored public development pack."""
import argparse
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from statistics import median
from time import perf_counter
from unittest.mock import patch

from neat import core
from neat.core import require
from neat.local_client import ask, open_source
from tools.indexed.__main__ import launcher
from . import reader, sample, truth
from .pack import QUESTIONS


def _reopen(rt, pdf: bytes, link: str) -> None:
    full = open_source(rt, link)
    span = open_source(rt, link, "bytes=5-23")
    require(full["statusCode"] == 200 and b64decode(full["body"], validate=True) == pdf)
    require(span["statusCode"] == 206 and b64decode(span["body"], validate=True) == pdf[5:24])
    require(span["headers"]["Content-Range"] == f"bytes 5-23/{len(pdf)}")
    require(open_source(rt, link, who="limited")["statusCode"] == 404)
    for bad in (link.replace("generation=1", "generation=2"), link.replace("edition=r1", "edition=r2"),
                link.replace("document=games", "document=other")):
        require(bad != link and open_source(rt, bad)["statusCode"] == 404)


def measure(rt, pdf: bytes) -> dict:
    adapter = rt.indexed.adapter
    engine = adapter.engine
    require(sha256(pdf).hexdigest() == truth.PDF and engine.head["build"] == truth.BUILD)
    counts, misses, times = Counter(), [], []
    nominate, ranks = engine.nominate, []

    def record(*args, **kwargs):
        ranks[:] = nominate(*args, **kwargs)
        return ranks.copy()

    with patch.object(engine, "nominate", side_effect=record) as calls:
        for pins in (dict(who="limited"), dict(edition="r2"), dict(generation=2)):
            require(ask(rt, QUESTIONS[0][0], **pins) == dict(status="withheld"))
        require(not calls.called)
        for i, (question, status, keys) in enumerate(QUESTIONS, 1):
            ranks.clear()
            before = calls.call_count
            gold = truth.expected(status, keys)
            start = perf_counter()
            got = ask(rt, question, edition="r1", generation=1)
            times.append((perf_counter()-start)*1000)
            require(got["status"] in ("sources", "verified", "ambiguous", "abstained"))
            counts["nominations"] += calls.call_count - before
            blocked = status == "blocked" and calls.call_count != before
            matched = core.canonical(gold) == core.canonical(got) and not blocked
            if not matched:
                misses.append(i)
            group = "delivery" if "evidence" in gold else status
            counts[group] += matched
            if "evidence" in gold:
                for n in (5, 8):
                    counts[f"all_seeds_top{n}"] += set(gold["candidates"]) <= set(ranks[:n])
            rows = got.get("evidence", [])
            counts["incorrect_delivery"] += bool(rows) and not matched
            required = Counter(row["link"] for row in gold.get("evidence", []))
            actual = Counter(row["link"] for row in rows)
            counts["omitted"] += (required - actual).total()
            counts["extra"] += (actual - required).total()
            for row in rows:
                _reopen(rt, pdf, row["link"])
                counts["pairs"] += 1
    return dict(counts, misses=misses, search_median_ms=round(median(times), 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", action="store_true")
    args = parser.parse_args()
    with launcher(args.standalone) as graph:
        rt, pdf = sample.build(graph)
        baseline = measure(rt, pdf)
        candidate = measure(reader.enable(rt), pdf)
    print(core.canonical(dict(baseline=baseline, candidate=candidate)).decode())
    require(set(candidate["misses"]) <= set(baseline["misses"]))
    require(candidate["delivery"] >= baseline["delivery"] + 8 and candidate["ambiguous"] >= 3)
    require(candidate["abstained"] == 8 and candidate["blocked"] == 4)
    require(candidate["extra"] == candidate["incorrect_delivery"] == 0)


if __name__ == "__main__":
    main()
