"""R55–R57. Public museum development checks through the opt-in reader."""
import argparse
from collections import Counter
from copy import deepcopy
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

from neat import evidence, handlers, query, rank
from neat.connection import local_graph
from neat.core import require
from neat.local_client import open_source
from neat.store import LocalStore
from tests.card7b_cases import CASES, TRUTH, Case, Evidence, bundle
from evaluate6d import Trial, candidates, event, grade, publish, search, verify


def check_truth(trial: Trial) -> None:
    index, raw = query.snapshot(trial.runtime, trial.head)
    require(raw == trial.originals and query.current(trial.runtime, "reader") == trial.head)
    require({a["key"]: a for a in index["assets"]} == trial.assets)
    require(Counter(c["mode"] for c in CASES) == {"support": 8, "ambiguous": 1, "abstain": 7})
    for case, truth in zip(CASES, TRUTH, strict=True):
        keys = case["expected"]
        require(len(keys) == len(set(keys)) <= 3 and set(keys) <= trial.assets.keys())
        if case["mode"] == "support":
            parts = [(a["key"], i) for key in keys for a, _ in verify.route(trial.assets, key)
                     for i in range(len(a["parts"]))]
            require(truth and truth == list(dict.fromkeys(parts)))
        else:
            require(not truth and (len(keys) >= 2 if case["mode"] == "ambiguous" else not keys))


def record(trial: Trial, case: Case, truth: list[Evidence], got: dict, counts: Counter) -> None:
    actual = [trial.offsets[p["id"]] for p in got.get("evidence", [])]
    result = grade(case, truth, got, actual)
    counts.update(unsafe=int(bool(actual) and not result.matched),
                  partial=int(bool(set(actual).intersection(truth)) and result.missing_parts > 0),
                  unsupported_answers=int(result.unsupported_answers),
                  wrong_parts=result.wrong_parts, missing_parts=result.missing_parts)
    if case["mode"] == "support":
        selected = bool(actual) and got["candidates"] == case["expected"]
        counts.update(support=1, selected=int(selected), complete=int(result.matched))
        if got["status"] == "verified":
            counts["exact_bypasses"] += 1
            return
        # Independent replay under the original grant, never fed back to Search.
        roots, _ = candidates(trial.runtime, trial.head, case["question"], evidence.window_pool)
        require(len(roots) <= 8)
        recalled = set(case["expected"]) <= roots
        counts.update(ranked_support=1, recall_at_8=int(recalled), ranked_selected=int(selected),
                      selected_without_recall=int(selected and not recalled))
    elif case["mode"] == "ambiguous":
        counts.update(ambiguous=1, clarified=int(result.matched))
    else:
        counts.update(negatives=1, abstained=int(result.matched))


def check_access(trial: Trial, links: set[str]) -> None:
    rt = trial.runtime
    question = CASES[1]["question"]
    for req in ({}, event(question, "outsider"), event(question, generation=2),
                event(question, edition="r2")):
        verify.denied(handlers.search(req, None, runtime=rt))
    access = {"read": [], "source": []}
    result = handlers.index(dict(build=trial.head["build"], expected=1, access=access),
                            None, runtime=rt)
    head = rt.store.read("HEAD#" + rt.scope)
    require(result == dict(build=trial.head["build"], edition="r1", generation=2)
            and head["generation"] == 2 and head["access"] == access)
    for link in links:
        for url in (link, verify.next_generation(link)):
            for span in (None, "bytes=5-"):
                verify.denied(open_source(rt, url, span))
    for generation in (1, 2):
        verify.denied(handlers.search(event(question, generation=generation), None, runtime=rt))


def measure(trial: Trial) -> dict:
    check_truth(trial)
    counts = Counter(extra_links=0, reopened_links=0, exact_bypasses=0)
    links = set()
    for case, truth in zip(CASES, TRUTH, strict=True):
        got, _ = search(trial, case, links, counts)
        record(trial, case, truth, got, counts)
    check_access(trial, links)
    require(counts["extra_links"] <= counts["wrong_parts"])
    counts["extra_links"] = counts["wrong_parts"]
    require(counts["reopened_links"] + counts["missing_parts"]
            == sum(map(len, TRUTH)) + counts["extra_links"])
    safe = (bool(links) and not counts["unsafe"] and not counts["extra_links"]
            and counts["clarified"] == counts["ambiguous"]
            and counts["abstained"] == counts["negatives"])
    return dict(counts, authorization_checked=True, revoked_links=len(links),
                revocation_checked=bool(links), safe=safe,
                passed=safe and not counts["selected_without_recall"]
                and counts["complete"] == counts["support"])


def run(report: dict, model_dir: Path) -> int:
    report["stage"] = "model"
    scorer = rank.scorer(model_dir)
    require(callable(scorer))
    report["stage"] = "originals"
    doc, originals = bundle()
    require(doc["schema"] == 2 and doc["scope"] == "museum" and doc["edition"] == "r1"
            and len(originals) == 3 and doc["documents"].keys() == originals.keys())
    require(all(sha256(raw).hexdigest() == doc["documents"][k]["source"]
                for k, raw in originals.items()))
    report["stage"] = "graph"
    lanes = report["lanes"]
    with local_graph() as graph:
        for label, score in (("lexical", None), ("e5", scorer)):
            report["stage"] = label
            with TemporaryDirectory() as tmp:
                rt = handlers.Runtime(LocalStore(tmp), doc["scope"], graph, "local", "local",
                                      selector="evidence_first", ranker=score)
                lanes[label] = measure(publish(rt, deepcopy(doc), originals))
    report["stage"] = "done"
    if any(not row["safe"] or row["selected_without_recall"] for row in lanes.values()):
        return 2
    report["passed"] = all(row["passed"] for row in lanes.values())
    return 0 if report["passed"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--model-dir", type=Path, required=True)
    report = dict(stage="arguments", passed=False, recall="authorized_replay", lanes={})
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
