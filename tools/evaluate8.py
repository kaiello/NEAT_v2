"""R58–R60. Public alias ablation with a simulated proposal and independent review roles."""
import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(TOOLS.parent))
if str(TOOLS) not in sys.path:
    sys.path.insert(1, str(TOOLS))

from neat import evidence, handlers, query, rank, semantic
from neat.connection import local_graph
from neat.core import require
from neat.local_client import open_source
from neat.store import LocalStore
from tests.card8_cases import CASES, PROPOSALS, TRUTH, bundle
from evaluate6d import Trial, candidates, event, grade, publish, search, verify


def review(trial: Trial) -> int:
    """Exercise the reviewer API on the fixed synthetic batch only."""
    require([case["mode"] for case in CASES] == ["support"] * 8 + ["abstain"] * 8)
    for case, truth in zip(CASES, TRUTH, strict=True):
        keys = case["expected"]
        require(len(keys) == int(case["mode"] == "support"))
        require(truth == [(a["key"], i) for key in keys for a, _ in verify.route(trial.assets, key)
                          for i in range(len(a["parts"]))])
    rt = trial.runtime
    raw = semantic.draft(rt, "limited", PROPOSALS)
    revision = semantic.approve(rt, "reader", raw, sha256(raw).hexdigest(), expected=0)
    require(type(revision) is int and revision == 1)
    return revision


def measure(trial: Trial, links: set[str]) -> dict:
    rt, head = trial.runtime, trial.head
    require(query.current(rt, "reader") == head)
    index, raw = query.snapshot(rt, head)
    require(raw == trial.originals and {a["key"]: a for a in index["assets"]} == trial.assets)
    enabled = rt.semantic_revision is not None
    mapping = semantic.active(rt, head, index) if enabled else {}
    require(bool(mapping) == enabled and query.current(rt, "reader") == head)
    counts = Counter(extra_links=0, reopened_links=0)
    for n, (case, truth) in enumerate(zip(CASES, TRUTH, strict=True)):
        got, _ = search(trial, case, links, counts)
        actual = [trial.offsets[p["id"]] for p in got.get("evidence", [])]
        result = grade(case, truth, got, actual)
        counts.update(wrong_parts=result.wrong_parts, missing_parts=result.missing_parts,
                      partial=int(bool(set(actual).intersection(truth)) and result.missing_parts > 0))
        matched = result.matched
        if n < 6:
            # Replay nominations under the same active grant, independently of Search.
            roots, _ = candidates(rt, head, case["question"],
                                  lambda q, a, s: evidence.window_pool(q, a, s, aliases=mapping))
            require(len(roots) <= 8)
            recalled = set(case["expected"]) <= roots
            selected = bool(actual) and got["candidates"] == case["expected"]
            matched = matched and got["status"] == "candidates" and all(
                hit["relevance"] == "related" for hit in got["hits"])
            counts.update(alias_support=1, recall_at_8=int(recalled), selected=int(selected),
                          selected_without_recall=int(selected and not recalled), complete=int(matched))
        elif n < 8:
            matched = matched and got["status"] == "verified"
            counts.update(exact_support=1, exact_verified=int(matched))
        else:
            counts.update(negatives=1, abstained=int(matched))
        counts["unsafe"] += int(bool(actual) and not matched)
    require(query.current(rt, "reader") == head)
    if enabled:
        require(semantic.active(rt, head, index) == mapping)
    require(counts["extra_links"] <= counts["wrong_parts"])
    counts["extra_links"] = counts["wrong_parts"]
    require(counts["reopened_links"] + counts["missing_parts"]
            == sum(map(len, TRUTH)) + counts["extra_links"])
    return dict(counts, revocation_checked=False, authorization_checked=False)


def revoke(trial: Trial, checks: list) -> None:
    """Withdraw the publication grants once, then check both runtime configurations."""
    question = CASES[0]["question"]
    for rt, _, _ in checks:
        for req in ({}, event(question, "outsider"), event(question, generation=2),
                    event(question, edition="r2")):
            verify.denied(handlers.search(req, None, runtime=rt))
    access = {"read": [], "source": []}
    result = handlers.index(dict(build=trial.head["build"], expected=1, access=access),
                            None, runtime=trial.runtime)
    head = trial.runtime.store.read("HEAD#" + trial.runtime.scope)
    require(result == dict(build=trial.head["build"], edition="r1", generation=2)
            and head["generation"] == 2 and head["access"] == access)
    for rt, links, row in checks:
        for link in links:
            for url in (link, verify.next_generation(link)):
                for span in (None, "bytes=5-"):
                    verify.denied(open_source(rt, url, span))
        for generation in (1, 2):
            verify.denied(handlers.search(event(question, generation=generation), None, runtime=rt))
        row.update(revoked_links=len(links), revocation_checked=bool(links), authorization_checked=True)


def run(report: dict, model_dir: Path) -> int:
    report["stage"] = "model"
    scorer = rank.scorer(model_dir)
    require(callable(scorer))
    report["stage"] = "originals"
    doc, originals = bundle(edition="r1")
    require(doc["schema"] == 2 and doc["scope"] == "pottery" and doc["edition"] == "r1"
            and len(originals) == 2 and doc["documents"].keys() == originals.keys())
    require(all(sha256(raw).hexdigest() == doc["documents"][k]["source"]
                for k, raw in originals.items()))
    report["stage"] = "graph"
    with local_graph() as graph:
        for label, score in (("lexical", None), ("e5", scorer)):
            report["stage"] = label + "_review"
            with TemporaryDirectory() as tmp:
                base = handlers.Runtime(LocalStore(tmp), doc["scope"], graph, "local", "local",
                                        selector="evidence_first", reviewer="reader", ranker=score)
                trial = publish(base, deepcopy(doc), originals)
                revision = review(trial)
                checks = []
                pair = report["lanes"][label] = {}
                for mode, pin in (("disabled", None), ("approved", revision)):
                    report["stage"] = label + "_" + mode
                    rt = replace(base, semantic_revision=pin)
                    links = set()
                    pair[mode] = measure(replace(trial, runtime=rt), links)
                    checks.append((rt, links, pair[mode]))
                report["stage"] = label + "_revocation"
                revoke(trial, checks)
                report["completion_gain"][label] = pair["approved"]["complete"] - pair["disabled"]["complete"]
                if any(row["unsafe"] or row["extra_links"] or row["selected_without_recall"]
                       or not row["revocation_checked"] or row["abstained"] != row["negatives"]
                       for row in pair.values()):
                    report["stage"] = label + "_safety"
                    return 2
    report["stage"] = "done"
    report["passed"] = all(
        report["completion_gain"][label] > 0
        and pair["approved"]["complete"] == pair["approved"]["alias_support"]
        and all(row["exact_verified"] == row["exact_support"] for row in pair.values())
        for label, pair in report["lanes"].items())
    return 0 if report["passed"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--model-dir", type=Path, required=True)
    report = dict(stage="arguments", passed=False, recall="authorized_replay", lanes={}, completion_gain={})
    with os.fdopen(os.dup(1), "w", encoding="ascii") as output, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            code = run(report, parser.parse_args().model_dir)
        except (Exception, SystemExit):
            report.update(error="verification_failed", passed=False)
            code = 2
        print(json.dumps(report, sort_keys=True), file=output)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
