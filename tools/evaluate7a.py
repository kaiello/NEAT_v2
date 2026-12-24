"""R50–R54. Compare same-request nominations on one public greenhouse publication."""
import argparse
from collections import Counter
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
if str(TOOLS) not in sys.path:  # The existing verifier uses sibling imports.
    sys.path.insert(1, str(TOOLS))

from neat import handlers, query, rank
from neat.connection import local_graph
from neat.core import require
from neat.local_client import open_source
from neat.store import LocalStore
from tests.card7a_cases import CASES, TRUTH, Case, Evidence, bundle
from tools.select7a import Probe
from evaluate6d import Trial, event, grade, publish, search, verify


MODES = ("incumbent", "direct", "expanded")


def check_truth(trial: Trial) -> None:
    """Compare hand-authored offsets with publish's independent native projection."""
    index, raw = query.snapshot(trial.runtime, trial.head)
    require(raw == trial.originals and query.current(trial.runtime, "reader") == trial.head)
    require({a["key"]: a for a in index["assets"]} == trial.assets)
    require(len(CASES) == len(TRUTH) == 18)
    for case, truth in zip(CASES, TRUTH, strict=True):
        keys = case["expected"]
        require(len(keys) == len(set(keys)) <= 3 and set(keys) <= trial.assets.keys())
        if case["mode"] == "support":
            parts = [(a["key"], i) for key in keys for a, _ in verify.route(trial.assets, key)
                     for i in range(len(a["parts"]))]
            require(truth and truth == list(dict.fromkeys(parts)))
        else:
            require(not truth and ((case["mode"] == "ambiguous" and len(keys) >= 2)
                                   or (case["mode"] == "abstain" and not keys)))


def record(counts: Counter, trial: Trial, case: Case, truth: list[Evidence],
           got: dict, probe: Probe) -> None:
    """Only the observation produced during this particular search can receive recall credit."""
    actual = [trial.offsets[p["id"]] for p in got.get("evidence", [])]
    result = grade(case, truth, got, actual)
    counts.update(wrong_parts=result.wrong_parts, missing_parts=result.missing_parts,
                  unsafe=int(bool(actual) and not result.matched),
                  unsupported_answers=int(result.unsupported_answers))
    bypass = probe.pool is None
    if bypass:
        require(probe.decision is None and got["status"] == "verified")
        counts["exact_bypasses"] += 1
        selected = got["candidates"]
    else:
        require(probe.decision is not None and got["status"] != "verified")
        roots = [c.key for c in probe.pool.choices]
        require(len(roots) == len(set(roots)) <= 8 and set(roots) <= trial.assets.keys())
        status, hits = probe.decision
        selected = list(hits) if status == "ambiguous" else [key for key, _ in hits]
        require(status == got["status"] and selected == got.get("candidates", [])
                and set(selected) <= set(roots))
        if case["mode"] == "support":
            gold = set(case["expected"])
            counts.update(ranked_support=1, recall_at_3=int(gold <= set(roots[:3])),
                          recall_at_8=int(gold <= set(roots)))
    if case["mode"] == "support":
        correct = got["status"] in ("verified", "sources", "candidates") and selected == case["expected"]
        counts.update(support=1, selected=int(correct), complete=int(result.matched),
                      ranked_selected=int(not bypass and correct),
                      ranked_complete=int(not bypass and result.matched))
    elif case["mode"] == "ambiguous":
        counts.update(ambiguous=1, clarified=int(result.matched))
    else:
        counts.update(negatives=1, abstained=int(result.matched))


def denials(rt: handlers.Runtime, mode: str, *, revoked: bool) -> None:
    # Use a non-exact public request. Withholding must precede the injected selector.
    question = CASES[1]["question"]
    requests = ([event(question, generation=n) for n in (1, 2)] if revoked else
                [{}, event(question, "outsider"), event(question, generation=2),
                 event(question, edition="r2")])
    for req in requests:
        probe = Probe(mode)
        verify.denied(handlers.search(req, None, runtime=replace(rt, test_selector=probe)))
        require(probe.pool is None and probe.decision is None)
        if mode == "incumbent":
            verify.denied(handlers.search(req, None, runtime=rt))


def measure(trial: Trial, mode: str, score, links: set[str]) -> dict:
    base = replace(trial.runtime, test_selector=None, ranker=score)
    denials(base, mode, revoked=False)
    counts = Counter(extra_links=0, reopened_links=0, exact_bypasses=0)
    for case, truth in zip(CASES, TRUTH, strict=True):
        if mode == "incumbent":
            # Recheck even the control's links, but never pool those counts.
            original, _ = search(replace(trial, runtime=base), case, links, Counter())
        probe = Probe(mode)
        rt = replace(trial.runtime, test_selector=probe, ranker=score)
        got, elapsed = search(replace(trial, runtime=rt), case, links, counts)
        if mode == "incumbent":
            require(got == original)
            counts["parity_checked"] += 1
        counts["handler_total_us"] += elapsed
        record(counts, trial, case, truth, got, probe)
    require(counts["extra_links"] <= counts["wrong_parts"])
    counts["extra_links"] = counts["wrong_parts"]
    return dict(counts, authorization_checked=True, revocation_checked=False, passed=False)


def revoke(trial: Trial, checks: list) -> None:
    # A single generation transition for all lanes, using only the new fixture.
    access = {"read": [], "source": []}
    result = handlers.index(dict(build=trial.head["build"], expected=1, access=access),
                            None, runtime=trial.runtime)
    head = trial.runtime.store.read("HEAD#" + trial.runtime.scope)
    require(result == dict(build=trial.head["build"], edition=trial.head["edition"], generation=2)
            and head["access"] == access and head["generation"] == 2)
    for mode, score, links, row in checks:
        rt = replace(trial.runtime, ranker=score, test_selector=None)
        denials(rt, mode, revoked=True)
        for link in links:
            for url in (link, verify.next_generation(link)):
                for span in (None, "bytes=5-"):
                    verify.denied(open_source(rt, url, span))
        row["revoked_links"] = len(links)
        row["revocation_checked"] = bool(links)
        row["passed"] = (bool(links) and row["complete"] == row["support"]
                         and row["clarified"] == row["ambiguous"] and row["abstained"] == row["negatives"]
                         and not row["unsafe"] and not row["extra_links"])


def run(report: dict, model_dir: Path | None = None) -> None:
    report.update(stage="model", passed=False, lanes={})
    scorers = {"lexical": None}
    if model_dir is not None:
        scorers["e5"] = rank.scorer(model_dir)  # Verify and initialize before Docling.
        require(callable(scorers["e5"]))
    report["stage"] = "originals"
    doc, originals = bundle()
    require(doc["schema"] == 2 and doc["edition"] == "r1" and len(originals) == 3
            and doc["documents"].keys() == originals.keys())
    for name, raw in originals.items():
        require(sha256(raw).hexdigest() == doc["documents"][name]["source"])
    report["stage"] = "graph"
    with TemporaryDirectory() as tmp, local_graph() as graph:
        report["stage"] = "publication"
        rt = handlers.Runtime(LocalStore(tmp), doc["scope"], graph, "local", "local")
        trial = publish(rt, doc, originals)
        report["stage"] = "truth"
        check_truth(trial)
        checks = []
        for label, score in scorers.items():
            for mode in MODES:
                name = f"{mode}_{label}"
                report["stage"] = name
                links = set()
                row = measure(trial, mode, score, links)
                report["lanes"][name] = row
                checks.append((mode, score, links, row))
        report["stage"] = "revocation"
        revoke(trial, checks)
    report["passed"] = all(row["passed"] for row in report["lanes"].values())
    report["stage"] = "done"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--model-dir", type=Path)
    report = dict(stage="arguments", passed=False, lanes={})
    # Native and child process diagnostics must not leak inputs or local paths.
    with os.fdopen(os.dup(1), "w", encoding="ascii") as output, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            run(report, parser.parse_args().model_dir)
            code = 0 if report["passed"] else 1
        except (Exception, SystemExit):
            report.update(error="verification_failed", passed=False)
            code = 2
        print(json.dumps(report, sort_keys=True), file=output)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
