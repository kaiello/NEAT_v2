"""R63. Opt-in local preview of the synthetic pavilion A1 pair. No deployed endpoint."""
from base64 import b64decode
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

from neat import core, handlers, query, rank
from neat.connection import local_graph
from neat.core import require
from neat.local_client import open_source, request
from neat.store import LocalStore
from tests.card8a_fixture import fixture, gold
from .inventory import PROFILE, SCHEMA, inventory
from .metrics import iou
from .preview import Approval, Preview, preview, review


QUESTION = "Please retrieve both original pages of Figure A1."


@dataclass(frozen=True)
class Publication:
    """Trusted operator pins and reviewed parts. Never constructed from a reader request."""
    build: str
    asset: bytes
    manifest: bytes
    pin: str
    approved: Approval | None


def _local(rt: handlers.Runtime) -> None:
    require(isinstance(rt.store, LocalStore) and rt.scope == "atelier"
            and rt.issuer == rt.audience == "local" and rt.selector == "evidence_first")


def prepare(rt: handlers.Runtime, edition: str) -> Publication:
    _local(rt)
    raw = fixture(edition)
    truth = [g for g in gold(edition) if g["name"] == "A1"]
    require(len(truth) == 2)
    source = rt.store.put(f"sources/{rt.scope}/{edition}.pdf", raw)
    parts = [dict(index=g["page"] - 1, quote=g["caption"]) for g in truth]
    labels = [f"L-{i}" for i in range(int(edition == "r1"), 10)]
    doc = dict(schema=1, scope=rt.scope, edition=edition, source=source, labels=labels,
               assets=[dict(key="A1", kind="figure", parts=parts)])
    ref = rt.store.put(f"manifests/{rt.scope}/{edition}.json", core.canonical(doc))
    build = handlers.ingest(dict(manifest=ref), None, runtime=rt)["build"]
    index, original = core.load(rt.store, rt.scope, build)
    require(original == raw and index["source"] == source)
    asset, = index["assets"]

    manifest = inventory(raw, rt.scope, edition, "manual", source["version"], [g["page"] for g in truth])
    private = core.canonical(manifest)
    pin = sha256(private).hexdigest()
    ids = []
    for item, expected in zip(manifest["assets"], truth, strict=True):
        require(all(item[k] == expected[k] for k in ("kind", "name", "page", "label", "caption", "continued")))
        require(item["status"] == "candidate" and item["reason"] == "unique"
                and item["box"] and iou(item["box"], expected["box"]) >= .90)
        ids.append(item["id"])
    return Publication(build, core.canonical(asset), private, pin, review(manifest, pin, ids))


def publish(rt: handlers.Runtime, release: Publication, expected: int, *, source: bool | None = None) -> int:
    _local(rt)
    event = dict(build=release.build, expected=expected)
    if source is not None:
        require(type(source) is bool)
        event["access"] = dict(read=["reader", "limited"], source=["reader"] if source else [])
    head = handlers.index(event, None, runtime=rt)
    require(head["build"] == release.build and head["generation"] == expected + 1)
    return head["generation"]


def _search(rt, release, manifest, head, who) -> list[dict]:
    """Reconstruct the complete permitted response before following either link."""
    pins = {k: head[k] for k in ("edition", "generation", "build")}
    body = dict(question=QUESTION, edition=head["edition"], generation=head["generation"])
    event = dict(request(who), httpMethod="POST", body=core.canonical(body).decode())
    response = handlers.search(event, None, runtime=rt)
    require(response["statusCode"] == 200 and query.current(rt, who, source=True) == head)
    result = core.decode(response["body"].encode())
    asset = core.decode(release.asset)
    evidence = []
    require(len(asset["parts"]) == 2 and asset["key"] == "A1" and asset["kind"] == "figure")
    for i, (part, item) in enumerate(zip(asset["parts"], manifest["assets"], strict=True)):
        require(item["name"] == asset["key"] and item["kind"] == asset["kind"]
                and item["continued"] is bool(i) and item["caption"] == part["quote"]
                and item["label"] == part["label"] == f"L-{i+1}" and item["page"] == part["page"])
        page = part["page"]
        url = f"/pilot/v1/source/{part['id']}?{urlencode(dict(pins, page=page))}#page={page}"
        evidence.append(dict(part, asset=asset["key"], kind=asset["kind"], link=url))
    path = [dict(id=asset["id"], via="DIRECT", evidence=[p["id"] for p in evidence])]
    hit = dict(seed=asset["key"], basis="reference", relevance="lookup", path=path)
    source = {k: manifest[k] for k in ("version", "sha256")}
    expected = dict(**pins, status="sources", scope=rt.scope, candidates=["A1"], hits=[hit],
                    source=source, view="original_page_only", evidence=evidence)
    require(core.canonical(result) == core.canonical(expected))
    return result["evidence"]


def render(rt: handlers.Runtime, release: Publication, generation: int,
           who: str = "reader") -> tuple[Preview, Preview] | None:
    """Local synthetic claims only. Return both images together or withhold everything."""
    try:
        _local(rt)
        head = query.current(rt, who, source=True)
        require(type(generation) is int and generation == head["generation"] and head["build"] == release.build)
        require(sha256(release.manifest).hexdigest() == release.pin)
        manifest = core.decode(release.manifest)
        require(manifest["schema"] == SCHEMA and manifest["profile"] == PROFILE
                and manifest["edition"] == head["edition"] and manifest["scope"] == rt.scope
                and manifest["document"] == "manual")
        rows = _search(rt, release, manifest, head, who)
        images = []
        for row, item in zip(rows, manifest["assets"], strict=True):
            response = open_source(rt, row["link"], who=who)
            require(response["statusCode"] == 200 and response["isBase64Encoded"] is True)
            raw = b64decode(response["body"], validate=True)
            require(sha256(raw).hexdigest() == manifest["sha256"] and query.current(rt, who, source=True) == head)
            image = preview(raw, manifest, release.pin, item["id"], release.approved)
            require(image.page == row["page"] and image.asset_id == item["id"]
                    and image.mode == ("region" if release.approved is not None else "page")
                    and image.sha256 == sha256(image.png).hexdigest())
            require(query.current(rt, who, source=True) == head)
            images.append(image)
        return images[0], images[1]
    except (ValueError, TypeError, KeyError, IndexError):
        return None


def smoke(model_dir: Path | None = None) -> dict:
    """Actual loopback graph, lexical and optional pinned model. No links or pixels in logs."""
    calls = 0
    lanes = {"lexical": None}
    if model_dir is not None:
        # The one-shot rank API isolates ONNX on Docling-first Windows.
        score = None if sys.platform == "win32" else rank.scorer(model_dir)

        def counted(text, windows):
            nonlocal calls
            values = rank.rank(text, windows, model_dir) if score is None else score(text, windows)
            calls += 1
            return values

        lanes["e5"] = counted
    counts = {lane: dict(searches=0, reopened=0, regions=0, scorer_calls=0) for lane in lanes}
    with TemporaryDirectory() as root, local_graph() as graph:
        rt = handlers.Runtime(LocalStore(root), "atelier", graph, "local", "local",
                              selector="evidence_first")
        first, second = prepare(rt, "r1"), prepare(rt, "r2")
        generation = 0
        for release, pages in ((first, [1, 2]), (second, [2, 3]), (first, [1, 2])):
            generation = publish(rt, release, generation, source=True if generation == 0 else None)
            for lane, ranker in lanes.items():
                before = calls
                result = render(replace(rt, ranker=ranker), release, generation)
                require(result and [p.page for p in result] == pages and all(p.mode == "region" for p in result))
                require((calls > before) == (lane == "e5"))
                counts[lane]["searches"] += 1
                counts[lane]["reopened"] += len(result)
                counts[lane]["regions"] += len(result)
                counts[lane]["scorer_calls"] += calls - before
        for who in ("limited", "outsider"):
            require(render(rt, first, generation, who) is None)
        require(render(rt, first, 1) is None and render(rt, second, 2) is None)
        revoked = publish(rt, first, generation, source=False)
        require(render(rt, first, revoked) is None)
    return dict(lanes=counts, denied=5, rollback=True, revoked=True)
