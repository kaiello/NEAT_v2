"""R54. Measure the frozen public loom matrix against both local readers."""
from collections import Counter
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
import json
from math import ceil
import os
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from typing import NamedTuple, TypedDict

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_card6c
import verify_handoff as verify
from neat import core, handlers, query, rank
from neat.connection import local_graph
from neat.core import require
from neat.extract import extract
from neat.local_client import open_source, request
from neat.store import LocalStore
from tests.card6d_cases import CASES, TRUTH, Case, Evidence, pack


type Metrics = dict[str, int | bool]


class Report(TypedDict):
    commit: str
    stage: str
    review: bool
    lanes: dict[str, Metrics]


class Grade(NamedTuple):
    matched: bool
    exact_evidence: bool
    wrong_evidence: bool
    wrong_parts: int
    missing_parts: int
    unsupported_answers: bool


def grade(case: Case, truth: list[Evidence], got: dict, actual: list[Evidence]) -> Grade:
    """Compare ordered part offsets separately from path integrity and seed recall."""
    mode = case["mode"]
    exact = mode == "support" and bool(truth) and actual == truth
    if mode == "support":
        matched = (exact and got["status"] in ("verified", "sources", "candidates")
                   and got["candidates"] == case["expected"])
    else:
        matched = not actual and verify.matches_case(case, got, set())
    return Grade(matched, exact, bool(actual) and actual != truth,
                 (Counter(actual) - Counter(truth)).total(),
                 (Counter(truth) - Counter(actual)).total(),
                 mode == "abstain" and bool(actual))


def candidates(rt: handlers.Runtime, head: dict, question: str,
               retrieve: Callable) -> tuple[set[str], set[Evidence]]:
    """Rerun nominations independently of the answer, under the same active grant."""
    def check() -> None:
        require(query.current(rt, "reader") == head)

    def guarded(term: str, chunks: list[str]) -> list[float]:
        check()
        scores = rt.ranker(term, chunks)
        check()
        return scores

    check()
    index, _ = query.snapshot(rt, head)
    check()
    pool = retrieve(question, index["assets"], guarded if rt.ranker else None)
    check()
    require(len(pool.choices) <= 16)
    seeds: set[str] = set()
    reachable: set[Evidence] = set()
    for choice in pool.choices:
        require(choice.key not in seeds)
        _, chain = query.authorized_path(rt, head, "reader", index, choice.key)
        check()
        require(type(choice.part) is int and 0 <= choice.part < len(chain[0]["parts"]))
        seeds.add(choice.key)
        for asset in chain:
            reachable.update((asset["key"], n) for n in range(len(asset["parts"])))
    return seeds, reachable


@dataclass(frozen=True)
class Trial:
    runtime: handlers.Runtime
    head: dict
    pins: dict
    assets: dict[str, dict]
    offsets: dict[str, Evidence]
    originals: dict[str, bytes]
    sources: dict[str, dict]


def publish(rt: handlers.Runtime, doc: dict, originals: dict[str, bytes]) -> Trial:
    ref = verify.staged(rt.store, doc, originals)
    event = {"manifest": ref}
    result = handlers.ingest(event, None, runtime=rt)
    require(result == handlers.ingest(event, None, runtime=rt))
    pages = {name: extract(raw) for name, raw in originals.items()}
    index = core.project(doc, pages, ref, rt.scope)
    require(result == dict(build=index["build"], edition=index["edition"]))
    access = core.grants(dict(read=["reader", "limited"], source=["reader"]))
    published = handlers.index(dict(build=result["build"], expected=0, access=access), None, runtime=rt)
    require(published == dict(result, generation=1))
    pins = dict(published, scope=rt.scope)
    head = query.current(rt, "reader", source=True)
    require(head == dict(pins, ticket=head["ticket"], access=access))
    assets = {a["key"]: a for a in index["assets"]}
    offsets = {p["id"]: (key, n) for key, a in assets.items() for n, p in enumerate(a["parts"])}
    return Trial(rt, head, pins, assets, offsets, originals, index["sources"])


def event(question: str, user: str = "reader", *, generation: int = 1, edition: str = "r1") -> dict:
    return dict(request(user), httpMethod="POST",
                body=json.dumps(dict(question=question, edition=edition, generation=generation)))


def search(trial: Trial, case: Case, links: set[str], counts: Counter[str]) -> tuple[dict, int]:
    req = event(case["question"], edition=trial.head["edition"])
    start = perf_counter_ns()
    response = handlers.search(req, None, runtime=trial.runtime)
    elapsed_us = (perf_counter_ns() - start) // 1000
    require(response["statusCode"] == 200)
    got = core.decode(response["body"].encode())
    require(isinstance(got, dict))
    # This reopens every link (including wrong ones), checks bytes, full/range
    # reads, unauthorized denials, path order, quoted text and document pins.
    verify.verify_result(trial.runtime, got, trial.assets, trial.pins, trial.originals,
                         trial.sources, links, counts,
                         case["expected"] if case["mode"] == "support" else [])
    require(query.current(trial.runtime, "reader") == trial.head)
    return got, elapsed_us


def revoke(trial: Trial, links: set[str]) -> None:
    rt = trial.runtime
    question = CASES[0]["question"]
    for req in ({}, event(question, "outsider"), event(question, generation=2),
                event(question, edition="r2")):
        verify.denied(handlers.search(req, None, runtime=rt))
    access = dict(read=[], source=[])
    published = handlers.index(dict(build=trial.head["build"], expected=1, access=access),
                               None, runtime=rt)
    require(published == dict(build=trial.head["build"], edition=trial.head["edition"], generation=2))
    head = rt.store.read("HEAD#" + rt.scope)
    require(head["access"] == access and head["generation"] == 2)
    for link in links:
        for url in (link, verify.next_generation(link)):
            for span in (None, "bytes=5-"):
                verify.denied(open_source(rt, url, span))
    for generation in (1, 2):
        verify.denied(handlers.search(event(question, generation=generation), None, runtime=rt))


def record(counts: Counter[str], trial: Trial, case: Case, truth: list[Evidence],
           got: dict, retrieve: Callable) -> None:
    parts = [trial.offsets[row["id"]] for row in got.get("evidence", [])]
    result = grade(case, truth, got, parts)
    mode = case["mode"]
    total, correct = {"support": ("support", "complete"), "ambiguous": ("ambiguous", "clarified"),
                      "abstain": ("negatives", "abstained")}[mode]
    counts[total] += 1
    counts[correct] += int(result.matched)
    counts.update(exact_evidence=int(result.exact_evidence), wrong_evidence=int(result.wrong_evidence),
                  wrong_parts=result.wrong_parts, missing_parts=result.missing_parts,
                  unsupported_answers=int(result.unsupported_answers))
    if mode == "support":
        seeds, reachable = candidates(trial.runtime, trial.head, case["question"], retrieve)
        gold = set(case["expected"])
        counts.update(gold_seeds=len(gold), gold_parts=len(truth),
                      candidate_seed_hits=len(seeds & gold),
                      candidate_part_hits=len(reachable.intersection(truth)),
                      candidate_seed_complete=int(gold <= seeds),
                      candidate_part_complete=int(reachable.issuperset(truth)))


def measure(trial: Trial, cases: list[Case], retrieve: Callable) -> Metrics:
    counts: Counter[str] = Counter(extra_links=0, reopened_links=0)
    links: set[str] = set()
    latency: list[int] = []
    for case, truth in zip(cases, TRUTH, strict=True):
        got, elapsed = search(trial, case, links, counts)
        latency.append(elapsed)
        record(counts, trial, case, truth, got, retrieve)
    revoke(trial, links)
    # The independent part truth must also protect against surplus parts
    # of an otherwise requested asset.
    require(counts["extra_links"] <= counts["wrong_parts"])
    counts["extra_links"] = counts["wrong_parts"]
    passed = (counts["complete"] == counts["support"] and counts["clarified"] == counts["ambiguous"]
              and counts["abstained"] == counts["negatives"] and not counts["extra_links"] and bool(links))
    warm = sorted(latency[1:])
    return dict(counts, authorization_checked=True, revocation_checked=bool(links), passed=passed,
                cold_us=latency[0], warm_p50_us=int(median(warm)), warm_p95_us=warm[ceil(.95 * len(warm)) - 1])


def run(report: Report) -> None:
    from neat.evidence import retrieve

    report["stage"] = "revision"
    report["commit"] = check_card6c.kit.revision()
    report["stage"] = "model"
    # Initialize the pinned local scorer before Docling loads native DLLs.
    scorer = rank.scorer(Path(os.environ["NEAT_MODEL_DIR"]))
    report["stage"] = "pack"
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        pack(root / "public")
        doc, originals, cases = verify.read_pack(root / "public")
        require(cases == CASES and len(originals) == 3)
        report["stage"] = "graph"
        with local_graph() as graph:
            for name, ranker in (("v3_lexical", None), ("v3_e5", scorer)):
                report["stage"] = name
                rt = handlers.Runtime(LocalStore(root / name), doc["scope"], graph,
                                      issuer="local", audience="local", ranker=ranker)
                trial = publish(rt, deepcopy(doc), originals)
                report["lanes"][name] = measure(trial, cases, retrieve)
    require(check_card6c.kit.revision() == report["commit"])
    report["review"] = (check_card6c.review(report["lanes"])
                        and all(row["authorization_checked"] for row in report["lanes"].values()))
    report["stage"] = "done"


def main() -> int:
    report = Report(commit="unknown", stage="args", review=False, lanes={})
    # Suppress native and subprocess diagnostics as well as Python tracebacks.
    with os.fdopen(os.dup(1), "w", encoding="ascii") as output, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            require(len(sys.argv) == 1)
            run(report)
            code = 0 if report["review"] else 1
        except Exception:
            code = 2
        print(json.dumps(report, sort_keys=True), file=output)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
