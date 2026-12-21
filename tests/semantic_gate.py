"""R16. Verbatim truth checks run only in the synthetic evaluation process."""
from base64 import b64decode
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from neat import core
from neat.fixtures import sample
from neat.local_client import ask, open_source
from .semantic_cases import DEV, HOLDOUT, REDIRECT, TRUTH


def check(condition, case):
    if not condition:
        raise RuntimeError("semantic gate failed at " + case)


def verify(rt, got, original, index, case):
    """Check every path, even non-gold hits. Never use model scores as truth."""
    assets = {a["key"]: a for a in index["assets"]}
    check(got["edition"] == "r1" and got["generation"] == 1 and got["scope"] == "stage"
          and got["build"] == index["build"] and got["view"] == "original_page_only"
          and got["source"]["sha256"] == sha256(original).hexdigest()
          and got["source"]["version"] == index["source"]["version"], case)
    hits = got.get("hits") or [{"seed": got["candidates"][0], "path": got["path"]}]
    check([h["seed"] for h in hits] == got["candidates"], case)
    if got["status"] != "verified":
        check("hits" in got and (got["status"] == "sources") ==
              all(h["basis"] == "reference" for h in hits), case)
        for h in hits:
            check(h["basis"] in {"reference", "lexical", "hybrid", "semantic"}, case)
            check(h["relevance"] == ("lookup" if h["basis"] == "reference" else "related"), case)
    wanted = {}
    for hit in hits:
        key = hit["seed"]
        route = [("DIRECT", key)]
        if key in REDIRECT:
            route.append(REDIRECT[key])
        check(len(hit["path"]) == len(route), case)
        for node, (via, asset) in zip(hit["path"], route):
            ref = assets[asset]
            check(node == dict(via=via, id=ref["id"], evidence=[p["id"] for p in ref["parts"]]), case)
            check(len(ref["parts"]) == len(TRUTH[asset]), case)
            for p, (page, label, line, quote) in zip(ref["parts"], TRUTH[asset]):
                check((p["page"], p["index"], p["label"], p["line"], p["quote"]) ==
                      (page, page - 1, label, line, quote), case)
                check(p["method"] == ("ocr" if page == 6 else "native"), case)
                wanted[p["id"]] = dict(p, asset=asset, kind=ref["kind"])
    check([row["id"] for row in got["evidence"]] == list(wanted), case)
    for row in got["evidence"]:
        data = dict(row)
        link = data.pop("link")
        check(data == wanted[row["id"]], case)
        check(link.startswith("/pilot/v1/source/" + row["id"] + "?")
              and link.endswith("#page=" + str(row["page"])), case)
        reply = open_source(rt, link)
        check(reply["statusCode"] == 200 and b64decode(reply["body"], validate=True) == original, case)
    return len(wanted)


def evaluate(rt, split, ranker):
    check(sha256(Path(__file__).with_name("semantic_cases.py").read_bytes()).hexdigest() ==
          "7282d737436b678a8132855e73039e53e5dfb6f5cb98c3e1da1e7ee0a7614245", "fixture")
    original = sample("r1")[0]
    head = rt.store.read("HEAD#" + rt.scope)
    index, raw = core.load(rt.store, rt.scope, head["build"])
    check(raw == original, "fixture original")
    rows = DEV if split == "dev" else HOLDOUT
    report = {}
    for name, worker in [("baseline", replace(rt, expand=False, ranker=None)),
                         ("lexical", replace(rt, expand=True, ranker=None)),
                         ("hybrid", replace(rt, expand=True, ranker=ranker))]:
        stats = dict(positive=0, discovered=0, supported=0, links=0, extra=0, misses=[],
                     abstentions=0, ambiguous=0, unrequested=[], exact_verified=0)
        for n, (question, mode, expected) in enumerate(rows, 1):
            case = f"{split}-{n}"
            got = ask(worker, question)
            status = got["status"]
            found = got.get("candidates", [])
            check(status in {"verified", "sources", "candidates", "ambiguous", "abstained"}
                  and len(found) <= 3 and len(set(found)) == len(found), case)
            if question in ("What is pull angle?", "Show B23(J)"):
                check(status == "verified", case)
            if status == "verified":
                check(mode == "exact" and found == expected, case)
                stats["exact_verified"] += 1
            if mode in ("abstain", "ambiguous"):
                check("evidence" not in got and "hits" not in got and "source" not in got, case)
                if mode == "abstain":
                    check(got == {"status": "abstained"}, case)
                    stats["abstentions"] += 1
                else:
                    check(status == "abstained" or (status == "ambiguous" and found == expected), case)
                    stats["ambiguous"] += int(status == "ambiguous")
                continue
            stats["positive"] += 1
            if mode == "exact" and found and name != "baseline":
                check(status in ("verified", "sources"), case)
            if "evidence" in got:
                stats["links"] += verify(worker, got, original, index, case)
            elif name != "baseline":
                check(status in ("abstained", "ambiguous"), case)
            if set(expected) <= set(found) and status != "ambiguous":
                stats["discovered"] += 1
                stats["supported"] += int(bool(got.get("evidence")))
            else:
                stats["misses"].append(case)
            extras = set(found) - set(expected)
            if extras:
                stats["extra"] += len(extras)
                stats["unrequested"].append([case, sorted(extras)])
        report[name] = stats
    return {"split": split, "k": 3, "lanes": report}
