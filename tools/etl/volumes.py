"""R70/R71. Local per-original inventory checkpoints. A seal grants no reader access."""
from dataclasses import dataclass
from hashlib import sha256
from typing import Callable

from neat import core
from neat.core import canonical, require
from tools.assets8a import contract, portable
from tools.assets8a.portable import Ref
from . import local_manifest
from .hybrid import bridge
from .pipeline import Objects, _object

Original = Callable[[Ref], tuple[Ref, bytes]]


@dataclass(frozen=True)
class _Source:
    """Keep one exact bounded original outside the small-object store."""
    store: Objects
    ref: Ref
    pdf: bytes
    job: str

    def _key(self, key: str) -> str:
        # Keep portable references stable but never repopulate another review's shards.
        require(key.startswith("asset-packages/v1/"))
        return f"volumes/{self.job}/{key}"

    def get(self, ref: Ref) -> bytes:
        return self.pdf if ref == self.ref else self.store.get(dict(ref, key=self._key(ref["key"])))

    def put(self, key: str, raw: bytes) -> Ref:
        return dict(self.store.put(self._key(key), raw), key=key)


def _saved(store: Objects, slot: str, ref: Ref) -> None:
    require(store.read(slot) == dict(generation=1, ref=ref))


def _commit(store: Objects, slot: str, data: dict, write: bool) -> Ref:
    raw = canonical(data)
    require(len(raw) <= portable.ROOT_LIMIT)
    key = "volumes/" + core.identify("slot", slot) + ".json"
    ref = _object(store, key, raw, write)
    if write:
        store.checkpoint(slot, ref)
    _saved(store, slot, ref)
    return ref


def _window(source: _Source, slot: str, name: str, plan: portable.Plan, locked: bool) -> tuple[Ref, dict]:
    prior = source.store.read(slot)
    if prior is None:
        require(not locked)
        from tools.assets8a.inventory import inventory
        _, scope, edition, _ = source.ref["key"].split("/")
        doc = inventory(source.pdf, scope, edition, name, source.ref["version"], plan["pages"])
        pointer = portable.export(source, doc, source.ref, plan=plan)
    else:
        pointer = portable._json(source.store, prior["ref"], portable.ROOT_LIMIT)
    ref = _commit(source.store, slot, pointer, prior is None)
    scope = source.ref["key"].split("/")[1]
    return ref, portable.load(source, pointer, scope=scope, original=source.ref, plan=plan)


def _page(page: dict, rows: list, anchors: dict, previous: list, transcript) -> list:
    """Match reviewed coordinates and resolve adjacency across package boundaries."""
    n = page["page"]
    lines = [line["text"] for line in page["lines"]]
    transcript.update(canonical([n, page["label"], page["method"], lines]) + b"\n")
    captions = {row["caption_ref"]: row for row in rows}
    resolved = []
    for i, line in enumerate(page["lines"], 1):
        anchor = anchors.pop((n, i), None)
        row = captions.pop(line["ref"], None)
        if anchor is None:
            require(row is None)  # Never lose an inventory caption.
            continue
        key, kind, part = anchor
        require(part["label"] == page["label"] and part["method"] == page["method"]
                and part["quote"] == line["text"] and part["region"] is None)
        if row is None:
            require(part["role"] in ("passage", "row"))
            continue
        require((row["name"], row["kind"], row["id"]) == (key, kind, part["occurrence"]))
        require(part["role"] == ("continuation" if row["continued"] else "caption"))
        if row["continued"]:
            require(contract.predecessor(previous, row))
        else:
            require(row["status"] == "candidate")
        resolved.append(dict(row, reason="unique", status="candidate"))
    require(not captions)
    return resolved


def _job(approved: str, name: str) -> str:
    return core.identify("volume-job/v1", contract.PROFILE, approved, name)


def _receipt(job: str, item: dict) -> dict:
    return dict(job=job, source=item["source"], size=item["size"], pages=item["pages"],
                page_proof=item["page_proof"], transcript=item["transcript"])


def _document(store: Objects, job: str, name: str, item: dict, original: Original, locked: bool) -> Ref:
    slot = "VOLUME#document#" + job
    prior = store.read(slot)
    require(not locked or prior is not None)
    observed, pdf = original(dict(item["source"]))
    require(observed == item["source"] and type(pdf) is bytes and len(pdf) == item["size"]
            and sha256(pdf).hexdigest() == observed["sha256"])
    if "page_proof" in item:
        # Reopen the same immutable original on replay. Only a completed
        # proof for this exact manifest can replace the full page scan.
        from . import local_pages
        if prior is None and "projection" in item:
            from . import local_spans
            local_spans.verify(pdf, item)
        elif prior is None:
            local_pages.verify(pdf, item)
        else:
            local_pages.recheck(pdf, item)
        return _commit(store, slot, _receipt(job, item), prior is None)
    source = _Source(store, item["source"], pdf, job)
    anchors = {(p["page"], p["line"]): (a["key"], a["kind"], p)
               for a in item["assets"] for p in a["parts"]}
    transcript = sha256()
    count, previous, windows = item["pages"], [], []
    for start in range(1, count+1, 16):
        plan = portable.Plan(page_count=count, pages=list(range(start, min(start+16, count+1))))
        key = f"VOLUME#window#{job}#{start}"
        ref, package = _window(source, key, name, plan, prior is not None)
        for page in package["pages"]:
            rows = [r for r in package["assets"] if r["page"] == page["page"]]
            previous = _page(page, rows, anchors, previous, transcript)
        windows.append(ref)
        del package
    require(not anchors and transcript.hexdigest() == item["transcript"])
    return _commit(store, slot, dict(job=job, windows=windows), prior is None)


def stage(store: Objects, raw: bytes, approved: str, original: Original, *,
          replay: bool = False, local_pages: bool = False) -> Ref:
    """The caller independently pins all reviewed parts, links and page transcripts."""
    require(type(replay) is bool and type(local_pages) is bool)
    bridge.project(raw, approved, lambda doc: canonical(doc) == raw, volume=True)
    manifest = core.decode(raw)
    require(local_pages or all("page_proof" not in d for d in manifest["documents"].values()))
    slot = "VOLUME#seal#" + approved
    locked = store.read(slot) is not None
    require(not replay or locked)
    ref = local_manifest.put(store, "volumes/" + approved + ".json", raw, not locked)
    documents = {name: _document(store, _job(approved, name), name, item, original, locked)
                 for name, item in manifest["documents"].items()}
    # One atomic, immutable pointer. Failed work never advances HEAD.
    seal = _commit(store, slot, dict(manifest=ref, documents=documents), not locked)
    require(check(store, approved, seal) == raw)
    return seal


def check(store: Objects, approved: str, seal: Ref) -> bytes:
    """Check the pinned root on reads. Run stage(replay=True) for full shard verification."""
    require(core.matches(core.ID, approved))
    slot = "VOLUME#seal#" + approved
    _saved(store, slot, seal)
    root = portable._json(store, seal, portable.ROOT_LIMIT)
    core.shape(root, "manifest documents")
    ref = root["manifest"]
    portable._ref(ref, "volumes/" + approved + ".json")
    require(ref["version"] == approved)
    raw = local_manifest.get(store, ref)
    docs = core.decode(raw)["documents"]
    require(root["documents"].keys() == docs.keys())
    for name, receipt in root["documents"].items():
        job = _job(approved, name)
        _saved(store, "VOLUME#document#" + job, receipt)
        doc = portable._json(store, receipt, portable.ROOT_LIMIT)
        if "page_proof" in docs[name]:
            require(canonical(doc) == canonical(_receipt(job, docs[name])))
        else:
            require(doc["job"] == job and len(doc["windows"]) == (docs[name]["pages"]+15)//16)
    return raw
