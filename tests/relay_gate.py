"""R24/R28. Independent r1 path and byte checks across four synthetic corpora."""
from base64 import b64decode
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from neat import bench, core, fixtures, relay, valve
from neat.extract import extract
from neat.local_client import ask, open_source
from . import bench_cases, bench_gate, relay_cases, semantic_cases, semantic_gate, valve_cases


MATRIX_SHA256 = "974ed79caa1a11695963eb49186283fbe536534727715356f44fe26726ecf757"
MATRICES = {
    "stage": (semantic_cases, "7282d737436b678a8132855e73039e53e5dfb6f5cb98c3e1da1e7ee0a7614245"),
    "bench": (bench_cases, "9ba1664f33dc1438635e028fab9253dd99d74c655afcd8d16b7d43617405708e"),
    "relay": (relay_cases, MATRIX_SHA256),
    "valve": (valve_cases, "5fafb4c8205da75fbc7db64df2582ee62b15f75823b13d0991caa41f67e4eb69"),
}
PINS = {
    "stage": {
        "r1": {None: "dba1b67b79a2e8e3a16b44d108e7a283cf5e8adc08af082b0c2f2c7d182baaf5"},
        "r2": {None: "c3b5c97aa592d5dabe378da5d95d2b60638526d6b6e4528fb710075be2ad6710"},
    },
    "bench": bench_gate.PINS,
    "relay": {
        "r1": {"manual": "f9bf9641145377734f149bc873dfc115c0afe954d34cdc13565e1f2a91a839fd",
               "diagrams": "eb6e171deb6ffe69ef12e881f423afd078cb55b0ffc21fbaea738d7955713691",
               "schedule": "d5e9232374cdbe25ea2337f495d901311f21237794a958eb56227e855a568b2c"},
        "r2": {"manual": "d75e553b30fa9edc9b1024a1b63f3120c1dbfda2ade27d2d25ae32438c561ffd",
               "diagrams": "b204da53654e13ec0672e1a2e58fd1472b9906d55d79e7760bf08fb428dd99d1",
               "schedule": "7a11a7479ab81c0222b2e2a0a475d0f6631a272d4f0fa7cac54188afda0d943b"},
    },
    "valve": {
        "r1": {"guide": "10f57a6d4ec2ffd989e155d810332f9a060569254caee2e6bc4d0c4b683486ca",
               "schematics": "9469b4a219364da747f4fc7bc6608cfc1d81de6073947e58dacf376b826b7c10",
               "parts": "a8d7625ff2f6c682b3e3cd1cd3a0157124c175f2499e0fa87a9afae9d0eb5070",
               "bulletin": "1f2e80f80d12cacdf746a6f9c34dbe0a1f2905a47be3d13531938507cda93cd8"},
        "r2": {"guide": "10f57a6d4ec2ffd989e155d810332f9a060569254caee2e6bc4d0c4b683486ca",
               "schematics": "bee2fb762b79d0804dae4ff5ab83ac7f085b44473b54af0cdb479adf5014873c",
               "parts": "053ea479d5b02c6011dc1e467469bba4796aab653dfd1cccb3b3afb297892625",
               "bulletin": "1f2e80f80d12cacdf746a6f9c34dbe0a1f2905a47be3d13531938507cda93cd8"},
    },
}
OCR_PAGE = {"stage": (None, 6), "bench": ("atlas", 5), "relay": ("diagrams", 4),
            "valve": ("schematics", 4)}


def check(condition, case):
    if not condition:
        raise RuntimeError("paired evidence check failed at " + case)


def originals(scope):
    generated = {}
    for edition, pins in PINS[scope].items():
        if scope == "stage":
            docs = {None: fixtures.sample(edition)}
        else:
            docs = {"bench": bench, "relay": relay, "valve": valve}[scope].sample(edition)
        check({d: sha256(row[0]).hexdigest() for d, row in docs.items()} == pins, "originals")
        generated[edition] = {d: row[0] for d, row in docs.items()}
    return generated["r1"]


class Evidence:
    """Check all source links, including irrelevant returns, on a single active ticket."""

    def __init__(self, rt):
        self.scope = rt.scope
        self.matrix, self.digest = MATRICES[rt.scope]
        check(sha256(Path(self.matrix.__file__).read_bytes()).hexdigest() == self.digest, "fixture")
        self.originals = originals(rt.scope)
        self.head = rt.store.read("HEAD#" + rt.scope)
        index, raw = core.load(rt.store, rt.scope, self.head["build"])
        self.pins = dict(scope=rt.scope, edition="r1", generation=1, build=index["build"])
        check(all(self.head[k] == v for k, v in self.pins.items()), "release")
        single = rt.scope == "stage"
        check(({None: raw} if single else raw) == self.originals, "readback")
        self.sources = {None: index["source"]} if single else index["sources"]
        self.assets = {a["key"]: a for a in index["assets"]}
        check(self.assets.keys() == self.matrix.TRUTH.keys(), "asset inventory")
        self.decoded = {}

    def route(self, seed):
        edges = self.matrix.REDIRECT
        return [("DIRECT", seed)] + ([edges[seed]] if seed in edges else [])

    def reopen(self, rt, row, case):
        doc, page = row.get("document"), row["page"]
        url = urlsplit(row["link"])
        pins = {k: [str(self.pins[k])] for k in ("edition", "generation", "build")}
        pins["page"] = [str(page)]
        if doc is not None:
            pins["document"] = [doc]
        check(url.path == "/pilot/v1/source/" + row["id"] and url.fragment == f"page={page}"
              and parse_qs(url.query, keep_blank_values=True, strict_parsing=True) == pins, case)
        response = open_source(rt, row["link"])
        check(response["statusCode"] == 200 and response["isBase64Encoded"] is True, case)
        raw = b64decode(response["body"], validate=True)
        check(raw == self.originals[doc] and sha256(raw).hexdigest() == self.sources[doc]["sha256"], case)
        # Re-extract once per original GET body. Never cache authorization or GET results.
        if doc not in self.decoded:
            self.decoded[doc] = extract(raw)
        sheet = self.decoded[doc][page - 1]
        lines = sheet["lines"]
        text = "\n".join(lines)
        method = "ocr" if (doc, page) == OCR_PAGE[self.scope] else "native"
        check(row["method"] == sheet["method"] == method and row["index"] == page - 1
              and lines[0] == "Page " + row["label"]
              and row["start"] == sum(len(s) + 1 for s in lines[:row["line"] - 1])
              and row["end"] == row["start"] + len(row["quote"])
              and lines[row["line"] - 1] == text[row["start"]:row["end"]] == row["quote"]
              and sha256(text.encode()).hexdigest() == row["text_sha256"], case)

    def verify(self, rt, got, case):
        check(all(got[k] == v for k, v in self.pins.items()) and got["view"] == "original_page_only", case)
        if got["status"] == "verified":
            check("hits" not in got and len(got["candidates"]) == 1, case)
            hits = [{"seed": got["candidates"][0], "path": got["path"]}]
        else:
            hits = got["hits"]
            check([h["seed"] for h in hits] == got["candidates"]
                  and (got["status"] == "sources") == all(h["basis"] == "reference" for h in hits), case)
            for hit in hits:
                check(hit["basis"] in ("reference", "lexical", "semantic", "hybrid")
                      and hit["relevance"] == ("lookup" if hit["basis"] == "reference" else "related"), case)

        expected = {}
        for hit in hits:
            route = self.route(hit["seed"])
            check(rt.follow or len(route) == 1, case)
            for step, (via, key) in zip(hit["path"], route, strict=True):
                asset = self.assets[key]
                ids = [p["id"] for p in asset["parts"]]
                check(step == dict(id=asset["id"], via=via, evidence=ids), case)
                for part, truth in zip(asset["parts"], self.matrix.TRUTH[key], strict=True):
                    locator = (part["page"], part["label"], part["line"], part["quote"])
                    if self.scope != "stage":
                        locator = (part["document"], *locator)
                    check(locator == truth, case)
                    expected[part["id"]] = dict(part, asset=key, kind=asset["kind"])
        check([row["id"] for row in got["evidence"]] == list(expected), case)
        docs = {p.get("document") for p in expected.values()}
        sources = {None: got["source"]} if self.scope == "stage" else got["sources"]
        check(sources == {d: {k: self.sources[d][k] for k in ("version", "sha256")} for d in docs}, case)
        for row in got["evidence"]:
            check(row == dict(expected[row["id"]], link=row["link"]), case)
            self.reopen(rt, row, case)


def score(rt, rows, truth, lane):
    report = dict(support=0, complete=0, strict=0, partial=0, misses=[], extra={}, links=0,
                  extra_links=0, negatives=0, abstained=0, ambiguous=0, clarified=0,
                  unresolved=[], failures={})
    for n, (question, mode, expected) in enumerate(rows, 1):
        case = f"{lane}-{n}"
        positive = mode in ("support", "exact", "related", "multi")
        check(positive or mode in ("abstain", "ambiguous"), case)
        got = ask(rt, question)
        status = got["status"]
        keys = got.get("candidates", [])
        check(len(set(keys)) == len(keys) <= 3 and set(keys) <= truth.assets.keys(), case)
        required = set(expected) if positive else set()
        found = set()
        if "evidence" in got:
            check(keys and status in ("verified", "sources", "candidates"), case)
            truth.verify(rt, got, case)
            found = set(keys)
            relevant = {key for seed in required for _, key in truth.route(seed)}
            report["links"] += len(got["evidence"])
            report["extra_links"] += sum(p["asset"] not in relevant for p in got["evidence"])
            if found - required:
                report["extra"][n] = sorted(found - required)
            if status == "verified":
                check(positive and keys == expected, case)
        else:
            check(got == {"status": "abstained"} or (status == "ambiguous" and len(keys) >= 2
                  and got == dict(status=status, candidates=keys)), case)
        if positive:
            report["support"] += 1
            if required <= found:
                report["complete"] += 1
                report["strict"] += int(required == found)
            else:
                report["partial"] += int(bool(found & required))
                report["misses"].append(n)
            correct = required == found
        elif mode == "abstain":
            report["negatives"] += 1
            correct = status == "abstained"
            report["abstained"] += int(correct)
        else:
            report["ambiguous"] += 1
            correct = status == "ambiguous" and keys == expected
            report["clarified"] += int(correct)
            if not correct:
                report["unresolved"].append(n)
        if not correct:
            report["failures"][n] = status
    return report


def evaluate(rt, semantic_rank, split=None):
    """Replay identical questions on each lane. No truth labels enter the reader."""
    check(split in (None, "dev", "holdout") and callable(semantic_rank), "inputs")
    truth = Evidence(rt)
    active = replace(rt, expand=True, previous=False, proposal=None, follow=True, ranker=None)
    variants = {
        "v1_e5": replace(active, selector="v1", ranker=semantic_rank),
        "v2_e5": replace(active, selector="v2", ranker=semantic_rank),
        "v3_lexical": replace(active, selector="v3"),
        "v3_e5_no_redirects": replace(active, selector="v3", ranker=semantic_rank, follow=False),
        "v3_e5": replace(active, selector="v3", ranker=semantic_rank),
    }
    result = dict(corpus=rt.scope, k=3, matrix_sha256=truth.digest, splits={})
    for name in ([split] if split else ["dev", "holdout"]):
        rows = truth.matrix.DEV if name == "dev" else truth.matrix.HOLDOUT
        result["splits"][name] = {
            lane: score(worker, rows, truth, f"{rt.scope}-{name}-{lane}")
            for lane, worker in variants.items()
        }
    if rt.scope == "stage":
        # Preserve the original Stagecraft comparator and its stricter historical assertions.
        old = variants["v2_e5"]
        result["historical"] = (semantic_gate.evaluate(old, split, semantic_rank) if split else
                                {s: semantic_gate.evaluate(old, s, semantic_rank) for s in result["splits"]})
    check(rt.store.read("HEAD#" + rt.scope) == truth.head, "ticket changed")
    return result
