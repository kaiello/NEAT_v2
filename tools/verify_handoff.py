"""R28. Check an operator-supplied synthetic pack against fresh local services."""
import argparse
from base64 import b64decode
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from draft_manifest import destination
from neat import core, handlers
from neat.connection import local_graph
from neat.core import require
from neat.extract import extract
from neat.local_client import open_source, request
from neat.store import LocalStore, MAX_BYTES, validate_ref


def read(path):
    safe = destination(path)
    require(safe.is_file() and safe.stat().st_nlink == 1)
    with safe.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(0 < len(raw) <= MAX_BYTES)
    return raw


def objects(doc):
    return {None: doc} if doc["schema"] == 1 else doc["documents"]


def logical(doc, name):
    suffix = "/" + name if name else ""
    return f"sources/{doc['scope']}/{doc['edition']}{suffix}.pdf"


def transport(pin, default, key):
    if isinstance(pin, str):
        return default, pin
    require(isinstance(pin, dict))
    if "key" in pin:
        validate_ref(pin)
        require(pin["key"] == key)
    else:
        require(set(pin) in ({"file", "sha256"}, {"sha256"}))
    return pin.get("file", default), pin["sha256"]


def read_pack(root):
    # In particular reject links on the pack root before listing anything.
    root = destination(Path(root) / "manifest.json").parent
    require(root.is_dir() and {p.name for p in root.iterdir()} == {"manifest.json", "cases.json", "pdfs"})
    folder = destination(root / "pdfs")
    require(folder.is_dir())
    names = {p.name for p in folder.iterdir()}
    require(1 <= len(names) <= 4 and all(core.matches(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,119}\.pdf", n)
                                       for n in names))
    doc = core.decode(read(root / "manifest.json"))
    require(isinstance(doc, dict) and type(doc.get("schema")) is int and doc["schema"] in (1, 2))
    single = doc["schema"] == 1
    core.shape(doc, "scope edition schema " + ("source labels assets" if single else "documents"))
    require(core.matches(core.SLUG, doc["scope"]) and core.matches(core.SLUG, doc["edition"]))
    docs = objects(doc)
    require(isinstance(docs, dict) and len(docs) == len(names))
    if not single:
        require(2 <= len(docs) <= 4 and all(core.matches(core.SLUG, name) for name in docs))
    originals = {}
    for name, item in docs.items():
        if not single:
            core.shape(item, "source labels assets")
        default = next(iter(names)) if single else name + ".pdf"
        file, digest = transport(item["source"], default, logical(doc, name))
        require(isinstance(file, str) and file in names and core.matches(core.ID, digest))
        raw = read(folder / file)
        require(sha256(raw).hexdigest() == digest)
        originals[name] = raw
        names.remove(file)
    require(not names)

    cases = core.decode(read(root / "cases.json"))
    require(isinstance(cases, list) and 1 <= len(cases) <= 256)
    keys = {a["key"] for d in docs.values() for a in d["assets"]}
    for case in cases:
        core.shape(case, "question mode expected")
        question, mode, expected = case["question"], case["mode"], case["expected"]
        require(isinstance(question, str) and question.strip() and question.isprintable()
                and len(question) <= 240)
        require(isinstance(expected, list) and all(isinstance(k, str) for k in expected))
        require(len(set(expected)) == len(expected) and set(expected) <= keys)
        require((mode == "support" and 1 <= len(expected) <= 3)
                or (mode == "ambiguous" and 2 <= len(expected) <= 3)
                or (mode == "abstain" and not expected))
    require(any(c["mode"] == "support" for c in cases))
    return doc, originals, cases


def staged(store, doc, originals):
    # All originals have passed digest and inventory checks before the first put.
    for name, item in objects(doc).items():
        item["source"] = store.put(logical(doc, name), originals[name])
    return store.put(f"manifests/{doc['scope']}/{doc['edition']}.json", core.canonical(doc))


def denied(response):
    require(response["statusCode"] == 404 and not response.get("isBase64Encoded")
            and json.loads(response["body"]) == {"status": "withheld"})


def check_bytes(rt, link, raw):
    full = open_source(rt, link)
    require(full["statusCode"] == 200 and full["isBase64Encoded"] is True
            and b64decode(full["body"], validate=True) == raw)
    # Verify the body beyond the shared %PDF- signature.
    part = open_source(rt, link, "bytes=5-")
    require(part["statusCode"] == 206 and part["isBase64Encoded"] is True
            and b64decode(part["body"], validate=True) == raw[5:]
            and part["headers"]["Content-Range"] == f"bytes 5-{len(raw)-1}/{len(raw)}")
    invalid = open_source(rt, link, f"bytes={len(raw)}-")
    require(invalid["statusCode"] == 416 and invalid["body"] == ""
            and invalid["headers"]["Content-Range"] == f"bytes */{len(raw)}")
    for user in ("limited", "outsider"):
        for span in (None, "bytes=0-4"):
            denied(open_source(rt, link, span, user))


def route(assets, key):
    via = "DIRECT"
    for _ in range(3):
        asset = assets[key]
        yield asset, dict(id=asset["id"], via=via, evidence=[p["id"] for p in asset["parts"]])
        if "see" not in asset:
            return
        key = asset["see"]
        via = "SEE_ALSO" if assets[key]["kind"] == "definition" else "REFERENCES"
    raise ValueError("unbounded path")


def verify_result(rt, got, assets, pins, originals, sources, links, stats, required):
    status = got["status"]
    if status == "abstained":
        require(got == {"status": "abstained"})
        return set()
    keys = got["candidates"]
    require(isinstance(keys, list) and 1 <= len(keys) <= 3 and len(set(keys)) == len(keys)
            and set(keys) <= assets.keys())
    if status == "ambiguous":
        require(len(keys) >= 2 and got == dict(status=status, candidates=keys))
        return set()
    require(status in ("verified", "sources", "candidates") and got["view"] == "original_page_only")
    require(all(got[k] == v for k, v in pins.items()))
    core.shape(got, "status scope edition build generation candidates evidence view "
               + ("source " if None in sources else "sources ")
               + ("path" if status == "verified" else "hits"))
    if status == "verified":
        require(len(keys) == 1)
        paths = [got["path"]]
    else:
        require([h["seed"] for h in got["hits"]] == keys)
        for hit in got["hits"]:
            core.shape(hit, "seed basis path relevance")
            require(hit["basis"] in ("reference", "lexical", "semantic", "hybrid"))
            require(hit["relevance"] == ("lookup" if hit["basis"] == "reference" else "related"))
        require((status == "sources") == all(h["basis"] == "reference" for h in got["hits"]))
        paths = [h["path"] for h in got["hits"]]
    expected = {}
    for key, path in zip(keys, paths, strict=True):
        trace = list(route(assets, key))
        require(path == [step for _, step in trace])
        for asset, _ in trace:
            for part in asset["parts"]:
                expected[part["id"]] = dict(part, asset=asset["key"], kind=asset["kind"])
    require([row["id"] for row in got["evidence"]] == list(expected))
    allowed = {a["key"] for k in required for a, _ in route(assets, k)}
    docs = {}
    for row in got["evidence"]:
        # Projection is from a separate PDF extraction, including OCR and ordered parts.
        link = row["link"]
        require(row == dict(expected[row["id"]], link=link))
        doc, page = row.get("document"), row["page"]
        docs[doc] = {k: sources[doc][k] for k in ("version", "sha256")}
        url = urlsplit(link)
        params = {k: [str(pins[k])] for k in ("edition", "generation", "build")}
        params["page"] = [str(page)]
        if doc is not None:
            params["document"] = [doc]
        require(url.path == "/pilot/v1/source/" + row["id"] and url.fragment == f"page={page}"
                and parse_qs(url.query, keep_blank_values=True, strict_parsing=True) == params)
        check_bytes(rt, link, originals[doc])
        links.add(link)
        stats["reopened_links"] += 1
        stats["extra_links"] += int(row["asset"] not in allowed)
    require(got["source"] == docs[None] if None in docs else got["sources"] == docs)
    return set(keys)

def next_generation(link):
    url = urlsplit(link)
    params = parse_qs(url.query, strict_parsing=True)
    require(params.get("generation") == ["1"])
    params["generation"] = ["2"]
    return url._replace(query=urlencode(params, doseq=True)).geturl()


def exercise(rt, index, cases, originals, stats):
    build = index["build"]
    head = handlers.index(dict(build=build, expected=0, access={
        "read": ["reader", "limited"], "source": ["reader"]}), None, runtime=rt)
    require(head == dict(build=build, edition=index["edition"], generation=1))
    pins = dict(head, scope=rt.scope)
    assets = {a["key"]: a for a in index["assets"]}
    sources = index["sources"] if "sources" in index else {None: index["source"]}
    links = set()
    for case in cases:
        mode = case["mode"]
        expected = case["expected"]
        event = dict(request("reader"), httpMethod="POST",
                     body=json.dumps(dict(question=case["question"], edition=head["edition"], generation=1)))
        response = handlers.search(event, None, runtime=rt)
        require(response["statusCode"] == 200)
        got = json.loads(response["body"])
        found = verify_result(rt, got, assets, pins, originals, sources, links, stats,
                              expected if mode == "support" else [])
        if mode == "support":
            stats["complete"] += int(set(expected) == found)
        elif mode == "ambiguous":
            stats["clarified"] += int(got == dict(status="ambiguous", candidates=expected))
        else:
            stats["abstained"] += int(got == {"status": "abstained"})
    revoked = handlers.index(dict(build=build, expected=1, access={"read": [], "source": []}),
                             None, runtime=rt)
    require(revoked == dict(head, generation=2))
    current = rt.store.read("HEAD#" + rt.scope)
    require(current["generation"] == 2 and current["access"] == {"read": [], "source": []})
    for link in links:
        for span in (None, "bytes=0-4"):
            denied(open_source(rt, link, span))
            # Replacing the stale generation must not bypass the withdrawn grant.
            denied(open_source(rt, next_generation(link), span))
    denied(handlers.search(dict(request("reader"), body=json.dumps(
        dict(question=cases[0]["question"]))), None, runtime=rt))
    stats["revocation_checked"] = bool(links)


def verify(root, semantic, stats):
    doc, originals, cases = read_pack(root)
    stats.update(support=sum(c["mode"] == "support" for c in cases),
                 negatives=sum(c["mode"] == "abstain" for c in cases),
                 ambiguous=sum(c["mode"] == "ambiguous" for c in cases))
    ranker = None
    if semantic:
        from neat.rank import scorer
        ranker = scorer(ROOT / "out/models")
    with TemporaryDirectory() as tmp:
        store = LocalStore(tmp)
        ref = staged(store, doc, originals)
        rt = handlers.Runtime(store, doc["scope"], issuer="local", audience="local", ranker=ranker)
        event = {"manifest": ref}
        result = handlers.ingest(event, None, runtime=rt)
        require(result == handlers.ingest(event, None, runtime=rt))
        # Reconstruct from trusted manifest and original bytes independently of
        # the completion artifact and graph. Never use search output as truth.
        pages = {k: extract(raw) for k, raw in originals.items()}
        index = core.project(doc, pages[None] if None in pages else pages, ref, rt.scope)
        require(result == dict(build=index["build"], edition=doc["edition"]))
        with local_graph() as graph:
            exercise(replace(rt, graph=graph), index, cases, originals, stats)
    stats["passed"] = (stats["complete"] == stats["support"] > 0
                       and stats["negatives"] == stats["abstained"]
                       and stats["ambiguous"] == stats["clarified"]
                       and stats["extra_links"] == 0 and stats["revocation_checked"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--semantic", action="store_true", help="use the pinned local E5 encoder")
    stats = dict(passed=False, support=0, complete=0, negatives=0, abstained=0, ambiguous=0,
                 clarified=0, extra_links=0, reopened_links=0, revocation_checked=False)
    # Suppress native extractor and subprocess diagnostics as well as Python
    # messages. Only this aggregate report is safe to share with an operator.
    with os.fdopen(os.dup(1), "w", encoding="ascii") as report, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            args = parser.parse_args()
            verify(args.pack, args.semantic, stats)
        except (Exception, SystemExit):
            stats["passed"] = False
            stats["error"] = "verification_failed"
        print(json.dumps(stats, sort_keys=True), file=report)
    return 0 if stats["passed"] else 1


if __name__ == "__main__":
    if sys.argv[1:] in (["--help"], ["-h"]):
        print("Usage: python -B tools/verify_handoff.py --pack DIRECTORY [--semantic]")
    else:
        raise SystemExit(main())
